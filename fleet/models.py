from django.db import models
from django.utils import timezone

class VehicleType(models.Model):
    """
    Dynamically managed vehicle classifications (e.g., Pickup, Motorcycle, Drone).
    Administrators can add, edit, or delete these at any time via the admin portal.
    """
    name = models.CharField(max_length=50, unique=True, verbose_name="Type Name")
    is_seacraft = models.BooleanField(
        default=False, 
        help_text="Check this if this type uses engine hours instead of kilometers (odometer)."
    )

    class Meta:
        verbose_name = "Vehicle Type"
        verbose_name_plural = "Vehicle Types"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({'Hours' if self.is_seacraft else 'KM'})"


class Vehicle(models.Model):
    STATUS_CHOICES = [
        ('AVAILABLE', 'Available / Ready for Deployment'),
        ('MAINTENANCE', 'Under Maintenance'),
        ('OUT_OF_SERVICE', 'Out of Service'),
    ]
    
    asset_id = models.CharField(max_length=50, unique=True, verbose_name="Plate No. / Hull ID")
    
    # RELINKING: Changed from a choices CharField to a dynamic ForeignKey relationship
    vehicle_type = models.ForeignKey(VehicleType, on_delete=models.PROTECT, related_name="vehicles")
    
    model_name = models.CharField(max_length=100, verbose_name="Brand & Model")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='AVAILABLE')
    
    current_odometer = models.IntegerField(default=0, help_text="Current KM (For Land Vehicles)")
    current_engine_hours = models.IntegerField(default=0, help_text="Current Engine Hours (For Seacrafts)")
    
    last_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    last_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    date_added = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.vehicle_type.name} - {self.asset_id}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        for part in self.parts.all():
            if part.check_expiration:
                notification_exists = WebNotification.objects.filter(part=part, is_resolved=False).exists()
                if not notification_exists:
                    WebNotification.objects.create(
                        part=part,
                        message=f"CRITICAL: The {part.part_name} on {self.vehicle_type.name} [{self.asset_id}] has reached its expiration limit."
                    )


class VehiclePart(models.Model):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="parts")
    part_name = models.CharField(max_length=100)
    
    lifespan_km = models.IntegerField(default=0)
    lifespan_hours = models.IntegerField(default=0)
    lifespan_months = models.IntegerField(default=0)
    
    last_replaced_odometer = models.IntegerField(default=0)
    last_replaced_hours = models.IntegerField(default=0)
    last_replaced_date = models.DateField(default=timezone.now)

    def __str__(self):
        return f"{self.part_name} ({self.vehicle.asset_id})"

    @property
    def check_expiration(self):
        today = timezone.now().date()
        # Checks metrics dynamically based on the associated Vehicle Type configuration
        if not self.vehicle.vehicle_type.is_seacraft and self.lifespan_km > 0:
            if (self.vehicle.current_odometer - self.last_replaced_odometer) >= self.lifespan_km:
                return True
        if self.vehicle.vehicle_type.is_seacraft and self.lifespan_hours > 0:
            if (self.vehicle.current_engine_hours - self.last_replaced_hours) >= self.lifespan_hours:
                return True
        if self.lifespan_months > 0:
            months_passed = (today.year - self.last_replaced_date.year) * 12 + today.month - self.last_replaced_date.month
            if months_passed >= self.lifespan_months:
                return True
        return False


class WebNotification(models.Model):
    part = models.ForeignKey(VehiclePart, on_delete=models.CASCADE, related_name="notifications")
    message = models.CharField(max_length=255)
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class VehicleIssue(models.Model):
    ISSUE_TYPES = [
        ('DAMAGE', 'Physical Damage / Accident'),
        ('MALFUNCTION', 'Mechanical / Electrical Malfunction'),
        ('REPLACEMENT', 'General Component Replacement Request'),
        ('OTHER', 'Other Maintenance Note'),
    ]
    STATUS_CHOICES = [
        ('PENDING', 'Reported / Pending Review'),
        ('IN_PROGRESS', 'Repair In Progress'),
        ('RESOLVED', 'Resolved / Fixed'),
    ]

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="issues")
    issue_type = models.CharField(max_length=20, choices=ISSUE_TYPES, default='MALFUNCTION')
    description = models.TextField(verbose_name="Details of Damage / Request")
    reported_by = models.CharField(max_length=100, default="Garage Mechanic")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_issue_type_display()} - {self.vehicle.asset_id} ({self.status})"