from django.db import models
from .utils import generate_tracking_id, calculate_sla_deadline


class Ward(models.Model):
    ward_number = models.IntegerField()
    ward_name = models.CharField(max_length=100)

    def __str__(self):
        return f"Ward {self.ward_number}: {self.ward_name}"


class Department(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()

    def __str__(self):
        return self.name


class IssueCategory(models.Model):
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    title = models.CharField(max_length=100)
    default_sla_hours = models.IntegerField(default=24)  # Default SLA in hours
    default_priority = models.CharField(
        max_length=50,
        choices=[('Low', 'Low'), ('Medium', 'Medium'), ('High', 'High')],
        default='Medium'
    )

    def __str__(self):
        return f"{self.title} ({self.department.name})"


class StaffProfile(models.Model):
    user = models.OneToOneField('auth.User', on_delete=models.CASCADE)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True)
    role = models.CharField(
        max_length=50,
        choices=[('Staff', 'Staff'), ('Manager', 'Manager')],
        default='Staff'
    )
    assigned_ward = models.ForeignKey(Ward, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        dept_name = self.department.name if self.department else "No Dept"
        return f"{self.user.username} - {self.role} ({dept_name})"


class Complaint(models.Model):
    tracking_id = models.CharField(max_length=20, unique=True, blank=True)
    citizen_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15)
    email = models.EmailField()
    ward = models.ForeignKey(Ward, on_delete=models.SET_NULL, null=True)
    category = models.ForeignKey(IssueCategory, on_delete=models.SET_NULL, null=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    priority = models.CharField(
        max_length=50,
        choices=[('Low', 'Low'), ('Medium', 'Medium'), ('High', 'High')],
        default='Medium'
    )
    status = models.CharField(
        max_length=50,
        choices=[('Pending', 'Pending'), ('In Progress', 'In Progress'), ('Resolved', 'Resolved')],
        default='Pending'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    sla_deadline = models.DateTimeField(null=True, blank=True)
    assigned_officer = models.ForeignKey(StaffProfile, on_delete=models.SET_NULL, null=True, blank=True)
    before_image = models.ImageField(upload_to='complaint_images/', null=True, blank=True)
    after_image = models.ImageField(upload_to='complaint_images/', null=True, blank=True)
    citizen_feedback = models.TextField(null=True, blank=True)
    rating = models.IntegerField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.tracking_id:
            self.tracking_id = generate_tracking_id(self.__class__)

        if not self.sla_deadline and self.category:
            self.sla_deadline = calculate_sla_deadline(self.category, start_time=self.created_at)

        super().save(*args, **kwargs)

    def __str__(self):
        return f"Complaint {self.tracking_id} - {self.title} ({self.status})"


class ComplaintLog(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE)
    updated_by = models.ForeignKey(StaffProfile, on_delete=models.SET_NULL, null=True)
    old_status = models.CharField(max_length=50)
    new_status = models.CharField(max_length=50)
    remarks = models.TextField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Log for Complaint {self.complaint.tracking_id} - {self.old_status} to {self.new_status}"


