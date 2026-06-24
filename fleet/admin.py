from django.contrib import admin
from .models import Vehicle, VehiclePart, WebNotification, VehicleType

class VehiclePartInline(admin.TabularInline):
    """Allows logistics to add parts directly on the vehicle creation screen."""
    model = VehiclePart
    extra = 1  # Provides 1 empty row by default to quickly add a component
    fields = ('part_name', 'lifespan_km', 'lifespan_hours', 'lifespan_months')


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ('asset_id', 'vehicle_type', 'model_name', 'status', 'current_odometer', 'current_engine_hours')
    list_filter = ('vehicle_type', 'status')
    search_fields = ('asset_id', 'model_name')
    ordering = ('asset_id',)
    inlines = [VehiclePartInline]
    
    fieldsets = (
        ('Core Asset Information', {
            'fields': ('asset_id', 'vehicle_type', 'model_name', 'status')
        }),
        ('Current Operational Metrics', {
            'fields': ('current_odometer', 'current_engine_hours'),
            'description': 'Update these values to systematically verify components and trigger maintenance workflows.'
        }),
        ('Future Telematics Data (GPS)', {
            'classes': ('collapse',), # Hides the section cleanly until expanded
            'fields': ('last_latitude', 'last_longitude'),
        }),
    )


@admin.register(VehiclePart)
class VehiclePartAdmin(admin.ModelAdmin):
    list_display = ('part_name', 'vehicle', 'get_lifespan_summary', 'last_replaced_date', 'check_expiration')
    list_filter = ('vehicle__vehicle_type',)
    search_fields = ('part_name', 'vehicle__asset_id')
    
    def get_lifespan_summary(self, obj):
        """Displays configured replacement durations dynamically inside rows."""
        metrics = []
        if obj.lifespan_km > 0: metrics.append(f"{obj.lifespan_km} KM")
        if obj.lifespan_hours > 0: metrics.append(f"{obj.lifespan_hours} Hours")
        if obj.lifespan_months > 0: metrics.append(f"{obj.lifespan_months} Mos.")
        return ", ".join(metrics) if metrics else "No Limit Set"
    get_lifespan_summary.short_description = "Configured Lifespan"


@admin.register(WebNotification)
class WebNotificationAdmin(admin.ModelAdmin):
    list_display = ('message', 'is_resolved', 'created_at')
    list_filter = ('is_resolved', 'created_at')
    readonly_fields = ('part', 'message', 'created_at') # Prevents accidental tampering with alerts

#added vehicle types
@admin.register(VehicleType)
class VehicleTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_seacraft')
    search_fields = ('name',)