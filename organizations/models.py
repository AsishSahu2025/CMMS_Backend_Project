from django.db import models
from django.db.models import Q

class Company(models.Model):
    company_name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=10, unique=True)
    password = models.CharField(max_length=128)
    reset_otp = models.CharField(max_length=6, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "company"

    def __str__(self):
        return self.company_name

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def __str__(self):
        return self.company_name


class Engineer(models.Model):

    class EngineerType(models.TextChoices):
        IN_HOUSE = "IN_HOUSE", "In-house"
        THIRD_PARTY = "THIRD_PARTY", "Third-party"

    company = models.ForeignKey("organizations.Company", on_delete=models.CASCADE, related_name="engineers",)
    service_provider = models.ForeignKey("maintenance.ServiceProvider", on_delete=models.SET_NULL,related_name="engineers", blank=True, null=True,)
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    password = models.CharField(max_length=128)
    reset_otp = models.CharField(max_length=6, blank=True, null=True)
    reset_otp_created_at = models.DateTimeField(blank=True, null=True)
    profile_photo = models.ImageField(upload_to="engineer_profiles/", blank=True, null=True,)
    engineer_type = models.CharField(max_length=20, choices=EngineerType.choices,)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "engineers"
        constraints = [
            models.UniqueConstraint(
                fields=["company", "phone"],
                condition=Q(phone__isnull=False) & ~Q(phone=""),
                name="unique_engineer_phone_per_company",
            ),
            models.UniqueConstraint(
                fields=["company", "email"],
                condition=Q(email__isnull=False) & ~Q(email=""),
                name="unique_engineer_email_per_company",
            ),
        ]

    def __str__(self):
        return self.name

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False