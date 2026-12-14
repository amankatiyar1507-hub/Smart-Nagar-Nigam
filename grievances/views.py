from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.utils import timezone

from .models import (
    Ward,
    Department,
    IssueCategory,
    StaffProfile,
    Complaint,
    ComplaintLog,
)
from .utils import get_sla_status, is_complaint_overdue

COMPLAINT_STATUS_CHOICES = ["Pending", "In Progress", "Resolved"]


def home_and_stats(request):
    total_complaints = Complaint.objects.count()
    resolved_count = Complaint.objects.filter(status="Resolved").count()
    pending_count = Complaint.objects.exclude(status="Resolved").count()

    ward_summary = (
        Ward.objects.annotate(
            total=Count("complaint"),
            resolved=Count("complaint", filter=Q(complaint__status="Resolved")),
            pending=Count("complaint", filter=~Q(complaint__status="Resolved")),
        )
        .order_by("ward_number")
    )

    category_summary = (
        IssueCategory.objects.select_related("department")
        .annotate(
            total=Count("complaint"),
            resolved=Count("complaint", filter=Q(complaint__status="Resolved")),
            pending=Count("complaint", filter=~Q(complaint__status="Resolved")),
        )
        .order_by("title")
    )

    context = {
        "total_complaints": total_complaints,
        "resolved_count": resolved_count,
        "pending_count": pending_count,
        "ward_summary": ward_summary,
        "category_summary": category_summary,
    }
    return render(request, "grievances/home.html", context)


def submit_complaint(request):
    wards = Ward.objects.order_by("ward_number")
    categories = IssueCategory.objects.select_related("department").order_by("title")

    if request.method == "POST":
        citizen_name = request.POST.get("citizen_name", "").strip()
        phone_number = request.POST.get("phone_number", "").strip()
        email = request.POST.get("email", "").strip()
        ward_id = request.POST.get("ward")
        category_id = request.POST.get("category")
        title = request.POST.get("title", "").strip()
        description = request.POST.get("description", "").strip()
        before_image = request.FILES.get("before_image")

        ward = Ward.objects.filter(id=ward_id).first() if ward_id else None
        category = IssueCategory.objects.filter(id=category_id).first() if category_id else None

        if not citizen_name or not phone_number or not title or not description:
            messages.error(request, "Kripya naam, phone number, title aur description zaroor bharein.")
        else:
            # Complaint.save() automatically generates tracking_id and sla_deadline
            complaint = Complaint.objects.create(
                citizen_name=citizen_name,
                phone_number=phone_number,
                email=email,
                ward=ward,
                category=category,
                title=title,
                description=description,
                priority=category.default_priority if category else "Medium",
                status="Pending",
                before_image=before_image,
            )

            staff_actor = (
                StaffProfile.objects.filter(user=request.user).first()
                if request.user.is_authenticated
                else None
            )

            ComplaintLog.objects.create(
                complaint=complaint,
                updated_by=staff_actor,
                old_status="None",
                new_status=complaint.status,
                remarks="Complaint submitted by citizen.",
            )

            messages.success(
                request,
                f"Complaint darj ho gayi hai! Aapki Tracking ID: {complaint.tracking_id}",
            )
            return redirect(f"/track/?tracking_id={complaint.tracking_id}")

    context = {
        "wards": wards,
        "categories": categories,
    }
    return render(request, "grievances/submit_complaint.html", context)


def track_complaint(request):
    tracking_id = (
        request.GET.get("tracking_id") or request.POST.get("tracking_id") or ""
    ).strip().upper()
    complaint = None
    logs = []
    sla_status = None

    if tracking_id:
        complaint = (
            Complaint.objects.select_related("ward", "category", "category__department", "assigned_officer__user")
            .filter(tracking_id=tracking_id)
            .first()
        )
        if complaint:
            if request.method == "POST" and request.POST.get("action") == "feedback":
                if complaint.status == "Resolved":
                    feedback_text = request.POST.get("citizen_feedback", "").strip()
                    rating_raw = request.POST.get("rating", "").strip()

                    rating_val = None
                    if rating_raw.isdigit():
                        parsed = int(rating_raw)
                        if 1 <= parsed <= 5:
                            rating_val = parsed

                    complaint.citizen_feedback = feedback_text
                    complaint.rating = rating_val
                    complaint.save(update_fields=["citizen_feedback", "rating"])
                    messages.success(request, "Aapka feedback aur rating save ho gayi hai. Dhanyavaad!")
                    return redirect(f"/track/?tracking_id={complaint.tracking_id}")
                else:
                    messages.warning(request, "Feedback sirf Resolved complaints par hi submit kiya ja sakta hai.")

            logs = ComplaintLog.objects.select_related("updated_by__user").filter(complaint=complaint).order_by("-updated_at")
            sla_status = get_sla_status(complaint)
        else:
            messages.error(request, f"Tracking ID '{tracking_id}' ke liye koi complaint nahi mili.")

    context = {
        "tracking_id": tracking_id,
        "complaint": complaint,
        "logs": logs,
        "sla_status": sla_status,
        "now": timezone.now(),
    }
    return render(request, "grievances/track_complaint.html", context)


@login_required
def dashboard(request):
    staff_profile = StaffProfile.objects.filter(user=request.user).first()
    is_admin_user = request.user.is_superuser or (
        staff_profile is not None and staff_profile.role == "Manager"
    )

    if is_admin_user:
        complaints_qs = Complaint.objects.select_related(
            "ward", "category", "category__department", "assigned_officer__user"
        )
    elif staff_profile:
        complaints_qs = Complaint.objects.select_related(
            "ward", "category", "category__department", "assigned_officer__user"
        ).filter(assigned_officer=staff_profile)
    else:
        complaints_qs = Complaint.objects.none()
        messages.warning(
            request,
            "Aapke account se koi StaffProfile linked nahi hai. Kripya Admin se sampark karein.",
        )

    status_filter = request.GET.get("status", "").strip()
    ward_filter = request.GET.get("ward", "").strip()
    category_filter = request.GET.get("category", "").strip()
    search_query = request.GET.get("q", "").strip()
    overdue_only = request.GET.get("overdue", "").strip() == "1"

    if status_filter:
        complaints_qs = complaints_qs.filter(status=status_filter)
    if ward_filter.isdigit():
        complaints_qs = complaints_qs.filter(ward_id=int(ward_filter))
    if category_filter.isdigit():
        complaints_qs = complaints_qs.filter(category_id=int(category_filter))
    if search_query:
        complaints_qs = complaints_qs.filter(
            Q(tracking_id__icontains=search_query)
            | Q(title__icontains=search_query)
            | Q(citizen_name__icontains=search_query)
            | Q(phone_number__icontains=search_query)
        )

    complaints_list = []
    for comp in complaints_qs.order_by("-created_at"):
        sla_state = get_sla_status(comp)
        is_over = is_complaint_overdue(comp)
        if overdue_only and not is_over:
            continue
        comp.sla_status = sla_state
        comp.is_overdue = is_over
        complaints_list.append(comp)

    officers = (
        StaffProfile.objects.select_related("user", "department", "assigned_ward")
        .filter(role="Staff")
        .order_by("user__username")
    )

    context = {
        "complaints": complaints_list,
        "staff_profile": staff_profile,
        "is_admin_user": is_admin_user,
        "officers": officers,
        "wards": Ward.objects.order_by("ward_number"),
        "categories": IssueCategory.objects.order_by("title"),
        "status_choices": COMPLAINT_STATUS_CHOICES,
        "filters": {
            "status": status_filter,
            "ward": ward_filter,
            "category": category_filter,
            "q": search_query,
            "overdue": overdue_only,
        },
    }
    return render(request, "grievances/dashboard.html", context)


@login_required
def update_complaint(request, pk):
    complaint = get_object_or_404(Complaint, pk=pk)
    staff_profile = StaffProfile.objects.filter(user=request.user).first()
    is_admin_user = request.user.is_superuser or (
        staff_profile is not None and staff_profile.role == "Manager"
    )

    # Field Officer can only update complaints assigned to them
    if not is_admin_user and complaint.assigned_officer != staff_profile:
        messages.error(request, "Aapko is complaint ko update karne ki anumati nahi hai.")
        return redirect("dashboard")

    officers = StaffProfile.objects.select_related("user", "department").filter(role="Staff")

    if request.method == "POST":
        old_status = complaint.status
        old_officer = complaint.assigned_officer

        new_status = request.POST.get("status", old_status).strip()
        officer_id = request.POST.get("assigned_officer", "").strip()
        remarks = request.POST.get("remarks", "").strip()
        after_image = request.FILES.get("after_image")

        if new_status not in COMPLAINT_STATUS_CHOICES:
            messages.error(request, "Invalid status select kiya gaya hai.")
            return redirect("update_complaint", pk=complaint.pk)

        new_officer = old_officer
        if is_admin_user:
            new_officer = StaffProfile.objects.filter(id=officer_id).first() if officer_id.isdigit() else None

        complaint.status = new_status
        if is_admin_user:
            complaint.assigned_officer = new_officer
        if after_image:
            complaint.after_image = after_image

        complaint.save()

        log_parts = []
        if old_status != new_status:
            log_parts.append(f"Status: {old_status} -> {new_status}")
        if is_admin_user and old_officer != new_officer:
            old_name = old_officer.user.username if old_officer else "Unassigned"
            new_name = new_officer.user.username if new_officer else "Unassigned"
            log_parts.append(f"Officer: {old_name} -> {new_name}")
        if after_image:
            log_parts.append("After photo uploaded")
        if remarks:
            log_parts.append(remarks)

        ComplaintLog.objects.create(
            complaint=complaint,
            updated_by=staff_profile,
            old_status=old_status,
            new_status=new_status,
            remarks=" | ".join(log_parts) if log_parts else "Complaint updated.",
        )

        messages.success(request, f"Complaint {complaint.tracking_id} successfully update ho gayi.")
        return redirect("dashboard")

    context = {
        "complaint": complaint,
        "officers": officers,
        "status_choices": COMPLAINT_STATUS_CHOICES,
        "is_admin_user": is_admin_user,
        "logs": ComplaintLog.objects.select_related("updated_by__user").filter(complaint=complaint).order_by("-updated_at"),
    }
    return render(request, "grievances/update_complaint.html", context)