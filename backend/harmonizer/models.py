from django.db import models
from django.utils import timezone
import json

class CPSE(models.Model):
    """Central Public Sector Enterprise (e.g. ONGC, IOCL, NTPC, BHEL, SAIL, GAIL, etc.)"""
    code = models.CharField(max_length=20, unique=True, help_text="CPSE Short Code (e.g., ONGC, IOCL, BHEL)")
    name = models.CharField(max_length=200, help_text="Full enterprise name")
    sector = models.CharField(max_length=100, help_text="Industry sector (e.g., Oil & Gas, Power, Heavy Engineering)")
    headquarters = models.CharField(max_length=100, blank=True, default='')
    contact_email = models.EmailField(blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "CPSE"
        verbose_name_plural = "CPSEs"
        ordering = ['code']

    def __str__(self):
        return f"{self.code} - {self.name}"


class MaterialCategory(models.Model):
    """Broad category for grouping materials under standard classification"""
    code = models.CharField(max_length=50, unique=True, help_text="Category code (e.g. CAT-PMP, CAT-VLV)")
    name = models.CharField(max_length=150, help_text="Category name (e.g. Pumps & Rotating Equipment)")
    description = models.TextField(blank=True, default='')
    unspsc_segment = models.CharField(max_length=20, blank=True, default='', help_text="UNSPSC 2-4 digit segment")
    standard_attributes = models.JSONField(
        default=list, 
        blank=True, 
        help_text="Key attributes expected for this category, e.g. ['size', 'material', 'rating']"
    )

    class Meta:
        verbose_name = "Material Category"
        verbose_name_plural = "Material Categories"
        ordering = ['name']

    def __str__(self):
        return f"{self.code}: {self.name}"


class HarmonizedStandardCode(models.Model):
    """Canonical Master Material Taxonomy (Unified Standard Material Code across all CPSEs)"""
    standard_code = models.CharField(max_length=50, unique=True, help_text="Master Harmonized Code (e.g., MHC-PMP-0010)")
    unspsc_code = models.CharField(max_length=20, blank=True, default='', help_text="UNSPSC 8-digit commodity code")
    standard_name = models.CharField(max_length=300, help_text="Standardized description in Noun-Modifier-Attribute schema")
    noun = models.CharField(max_length=100, help_text="Primary item noun, e.g. PUMP, VALVE, BOLT")
    modifier = models.CharField(max_length=100, blank=True, default='', help_text="First modifier, e.g. CENTRIFUGAL, GATE, HEXAGONAL")
    category = models.ForeignKey(MaterialCategory, on_delete=models.CASCADE, related_name='standard_items')
    standard_uom = models.CharField(max_length=20, default='EA', help_text="Standard Unit of Measure (EA, MTR, KG, SET, etc.)")
    specifications = models.JSONField(
        default=dict, 
        blank=True, 
        help_text="Key standardized physical attributes (rating, dimension, grade, standard)"
    )
    benchmark_unit_price = models.DecimalField(
        max_digits=12, 
        decimal_places=2, 
        default=0.00, 
        help_text="Benchmark reference price (INR) across CPSEs or GeM portal"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Harmonized Standard Code"
        verbose_name_plural = "Harmonized Standard Codes"
        ordering = ['standard_code']

    def __str__(self):
        return f"{self.standard_code} - {self.standard_name}"


class CPSEMaterialMaster(models.Model):
    """Individual CPSE ERP Local Material Master (raw item catalog before/after harmonization)"""
    STATUS_CHOICES = [
        ('PENDING', 'Pending AI Harmonization'),
        ('AI_RECOMMENDED', 'AI Recommended Match'),
        ('APPROVED', 'Harmonized & Approved'),
        ('REJECTED', 'Flagged / Needs Manual Review'),
        ('MANUAL_OVERRIDE', 'Manually Harmonized'),
    ]

    cpse = models.ForeignKey(CPSE, on_delete=models.CASCADE, related_name='materials')
    local_material_code = models.CharField(max_length=100, help_text="CPSE internal ERP material number")
    local_description = models.TextField(help_text="Raw material description as entered in CPSE ERP")
    clean_description = models.TextField(blank=True, default='', help_text="Preprocessed, normalized description")
    
    category = models.ForeignKey(MaterialCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='cpse_materials')
    local_uom = models.CharField(max_length=30, blank=True, default='EA', help_text="Local Unit of Measure")
    
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, help_text="Unit procurement cost (INR)")
    annual_procurement_qty = models.PositiveIntegerField(default=1, help_text="Annual procurement quantity")
    annual_spend = models.DecimalField(max_digits=15, decimal_places=2, default=0.00, help_text="Total annual spend in INR")
    
    oem_manufacturer = models.CharField(max_length=150, blank=True, default='')
    oem_part_no = models.CharField(max_length=100, blank=True, default='')
    extracted_attributes = models.JSONField(default=dict, blank=True, help_text="Extracted parameters via NLP")
    
    # Harmonization Link
    harmonized_code = models.ForeignKey(
        HarmonizedStandardCode, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='cpse_materials'
    )
    harmonization_status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='PENDING')
    confidence_score = models.FloatField(default=0.0, help_text="AI match confidence score (0.0 to 1.0)")
    ai_explanation = models.TextField(blank=True, default='', help_text="Rationale for AI recommendation")
    alternative_matches = models.JSONField(default=list, blank=True, help_text="Alternative candidate matches")
    
    # Clustering for cross-enterprise duplicate discovery
    cluster_id = models.IntegerField(null=True, blank=True, help_text="AI cluster ID for unmapped or similar items")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "CPSE Material Record"
        verbose_name_plural = "CPSE Material Records"
        unique_together = ('cpse', 'local_material_code')
        ordering = ['-updated_at']

    def save(self, *args, **kwargs):
        # Auto-compute annual spend
        self.annual_spend = float(self.unit_price) * int(self.annual_procurement_qty)
        super().save(*args, **kwargs)

    @property
    def price_variance(self):
        """Variance between CPSE price and standard benchmark price"""
        if self.harmonized_code and self.harmonized_code.benchmark_unit_price > 0:
            return float(self.unit_price) - float(self.harmonized_code.benchmark_unit_price)
        return 0.0

    @property
    def price_variance_percentage(self):
        if self.harmonized_code and self.harmonized_code.benchmark_unit_price > 0:
            diff = float(self.unit_price) - float(self.harmonized_code.benchmark_unit_price)
            return round((diff / float(self.harmonized_code.benchmark_unit_price)) * 100, 2)
        return 0.0

    def __str__(self):
        return f"[{self.cpse.code}] {self.local_material_code}: {self.local_description[:50]}"


class HarmonizationBatch(models.Model):
    """Batch run tracking for AI standardization cycles"""
    batch_id = models.CharField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    total_records = models.IntegerField(default=0)
    auto_harmonized = models.IntegerField(default=0)
    pending_review = models.IntegerField(default=0)
    avg_confidence = models.FloatField(default=0.0)
    status = models.CharField(max_length=30, default='COMPLETED')
    notes = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Harmonization Batch"
        verbose_name_plural = "Harmonization Batches"
        ordering = ['-created_at']

    def __str__(self):
        return f"Batch {self.batch_id} ({self.created_at.strftime('%Y-%m-%d %H:%M')})"


class HarmonizationAuditLog(models.Model):
    """Audit trail for compliance, traceability and human-in-the-loop decisions"""
    material = models.ForeignKey(CPSEMaterialMaster, on_delete=models.CASCADE, related_name='audit_logs')
    action = models.CharField(max_length=50, help_text="e.g. AI_MATCHED, APPROVED, REJECTED, MODIFIED")
    from_code = models.CharField(max_length=50, blank=True, default='')
    to_code = models.CharField(max_length=50, blank=True, default='')
    confidence = models.FloatField(default=0.0)
    performed_by = models.CharField(max_length=100, default='AI Engine')
    comment = models.TextField(blank=True, default='')
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Audit Log"
        verbose_name_plural = "Audit Logs"
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.material.local_material_code} - {self.action} at {self.timestamp.strftime('%Y-%m-%d %H:%M')}"
