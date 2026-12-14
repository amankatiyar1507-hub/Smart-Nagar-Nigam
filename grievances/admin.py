from django.contrib import admin
from .models import ComplaintLog, Ward, Department, IssueCategory, StaffProfile, Complaint

# Register your models here.

@admin.register(Ward)
class WardAdmin(admin.ModelAdmin):
    list_display = ('ward_number', 'ward_name')
    search_fields = ('ward_number', 'ward_name')

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)

@admin.register(IssueCategory)
class IssueCategoryAdmin(admin.ModelAdmin):
    list_display = ("title", "department", "default_sla_hours", "default_priority")
    list_filter = ("department", "default_priority")
    search_fields = ("title",)
   

@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'department', 'role', 'assigned_ward')
    search_fields = ('user__username', 'department__name')
    list_filter = ('department', 'role')

@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('tracking_id', 'citizen_name', 'ward', 'category', 'title', 'status', 'created_at')
    search_fields = ('tracking_id', 'citizen_name', 'title')
    list_filter = ('ward', 'category', 'status')



@admin.register(ComplaintLog)
class ComplaintLogAdmin(admin.ModelAdmin):
    list_display = ("complaint", "old_status", "new_status", "updated_by", "updated_at")
    list_filter = ("new_status", "updated_at")
    search_fields = ("complaint__tracking_id", "remarks")


