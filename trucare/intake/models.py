import os
import string
from django.utils.deconstruct import deconstructible
from django.core.files.storage import Storage, storages
from django.db import models
from django.contrib.postgres.fields import ArrayField
from django.contrib.auth import get_user_model
from auditlog.registry import auditlog

User = get_user_model()
# Create your models here.


def normalize_name(value):
    """Strip outer whitespace, drop punctuation, and title-case a single name (e.g. " o'brien-JR. " -> "Obrienjr")."""
    if not value:
        return value
    value = value.strip().translate(str.maketrans('', '', string.punctuation))
    return value.capitalize()




@deconstructible
class OverwriteStorage(Storage):
    """Uses the configured default storage and overwrites existing files."""

    def __init__(self):
        self.storage = storages["default"]

    def _open(self, name, mode="rb"):
        return self.storage.open(name, mode)

    def _save(self, name, content):
        if self.storage.exists(name):
            self.storage.delete(name)

        return self.storage.save(name, content)

    def delete(self, name):
        return self.storage.delete(name)

    def exists(self, name):
        return self.storage.exists(name)

    def url(self, name):
        return self.storage.url(name)

    def size(self, name):
        return self.storage.size(name)

    def get_accessed_time(self, name):
        return self.storage.get_accessed_time(name)

    def get_created_time(self, name):
        return self.storage.get_created_time(name)

    def get_modified_time(self, name):
        return self.storage.get_modified_time(name)


def intake_audio_upload_path(instance, filename):
    """One deterministic path per intake so each intake ever has at most one audio file on disk."""
    ext = os.path.splitext(filename)[1]
    return f"audio_files/intake_{instance.id}{ext}"

states = [
    ('AL', 'Alabama'),
    ('AK', 'Alaska'),
    ('AZ', 'Arizona'),
    ('AR', 'Arkansas'),
    ('CA', 'California'),
    ('CO', 'Colorado'),
    ('CT', 'Connecticut'),
    ('DE', 'Delaware'),
    ('FL', 'Florida'),
    ('GA', 'Georgia'),
    ('HI', 'Hawaii'),
    ('ID', 'Idaho'),
    ('IL', 'Illinois'),
    ('IN', 'Indiana'),
    ('IA', 'Iowa'),
    ('KS', 'Kansas'),
    ('KY', 'Kentucky'),
    ('LA', 'Louisiana'),
    ('ME', 'Maine'),
    ('MD', 'Maryland'),
    ('MA', 'Massachusetts'),
    ('MI', 'Michigan'),
    ('MN', 'Minnesota'),
    ('MS', 'Mississippi'),
    ('MO', 'Missouri'),
    ('MT', 'Montana'),
    ('NE', 'Nebraska'),
    ('NV', 'Nevada'),
    ('NH', 'New Hampshire'),
    ('NJ', 'New Jersey'),
    ('NM', 'New Mexico'),
    ('NY', 'New York'),
    ('NC', 'North Carolina'),
    ('ND', 'North Dakota'),
    ('OH', 'Ohio'),
    ('OK', 'Oklahoma'),
    ('OR', 'Oregon'),
    ('PA', 'Pennsylvania'),
    ('RI', 'Rhode Island'),
    ('SC', 'South Carolina'),
    ('SD', 'South Dakota'),
    ('TN', 'Tennessee'),
    ('TX', 'Texas'),
    ('UT', 'Utah'),
    ('VT', 'Vermont'),
    ('VA', 'Virginia'),
    ('WA', 'Washington'),
    ('WV', 'West Virginia'),
    ('WI', 'Wisconsin'),
    ('WY', 'Wyoming'),
]


Patient_Insurance_Choices = [
    ('Workmens_Compensation', 'Workmens Compensation'),
    ('RX_Insurance', 'RX Insurance'),
    ('PIP_Insurance', 'PIP Insurance')
]

class PatientInfo(models.Model):
    first_name = models.CharField(max_length=30)
    last_name = models.CharField(max_length=30)
    date_of_birth = models.DateField()
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    state = models.CharField(choices=states, max_length=20, blank=True, null=True)
    zip_code = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.first_name = normalize_name(self.first_name)
        self.last_name = normalize_name(self.last_name)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


""" Patient Insurance Information """

class PatientIntake(models.Model):
    patient = models.ForeignKey(PatientInfo, on_delete=models.CASCADE, related_name='intake')
    height = models.TextField(blank=True, null=True)
    weight = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    client = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True)
    intake_agent = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="intake_agent_patients",
        help_text="The intake agent who created this patient record.",
    )
    cordinator = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="cordinator_patients",
        help_text="The cordinator who is assigned to this patient.",
    )
    doctor = models.ForeignKey(
        "accounts.DoctorProfile",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="doctor_patients",
        help_text="The doctor who is assigned to this patient.",
    )

    allocated_pharmacy = models.ForeignKey(
        "accounts.AccountProfile",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="allocated_patients",
        help_text="The pharmacy allocated to this patient.",
    )

    status = models.CharField(max_length=50, null=True, blank=True, help_text="The status of the patient intake record.")

    billing_status = models.CharField(max_length=50, null=True, blank=True, help_text="The billing status of the patient intake record.")
    billing_notes = models.CharField(max_length=255, blank=True, null=True, help_text="Billing notes for this patient.")
    
    cordinator_disposition = models.CharField(max_length=255, blank=True, null=True, help_text="The disposition of the cordinator for this patient.")
    internal_notes = models.CharField(max_length=255, blank=True, null=True, help_text="Internal notes for this patient.")
    
    audio_file = models.FileField(
        upload_to=intake_audio_upload_path,
        storage=OverwriteStorage(),
        blank=True,
        null=True,
        help_text="Audio file related to the patient intake. Uploading a new file replaces the previous one.",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class Insurance(models.Model):

    INSURANCE_TYPES = [
        ("RX", "RX Insurance"),
        ("PIP", "PIP Insurance"),
        ("WC", "Workmen's Compensation"),
    ]

    patient = models.ForeignKey(
        PatientInfo,
        on_delete=models.CASCADE,
        related_name="insurances"
    )

    insurance_type = models.CharField(
        max_length=5,
        choices=INSURANCE_TYPES
    )

    primary_insured = models.BooleanField(default=False)

    # Common fields
    insurance_carrier = models.CharField(max_length=100, blank=True, null=True)
    carrier_phone = models.CharField(max_length=15, blank=True, null=True)

    # RX fields
    group_id = models.CharField(max_length=50, blank=True, null=True)
    patient_id_rx = models.CharField(max_length=50, blank=True, null=True)
    bin = models.CharField(max_length=20, blank=True, null=True)
    pcn = models.CharField(max_length=20, blank=True, null=True)

    # PIP / WC common
    adjuster_name = models.CharField(max_length=100, blank=True, null=True)
    adjuster_phone = models.CharField(max_length=15, blank=True, null=True)

    # PIP
    policy_number = models.CharField(max_length=50, blank=True, null=True)
    claim_number = models.CharField(max_length=100, blank=True, null=True)
    date_of_accident = models.DateField(blank=True, null=True)

    # Workmen's Compensation
    payer_name = models.CharField(max_length=100, blank=True, null=True)
    date_of_injury = models.DateField(blank=True, null=True)
    employer_name = models.CharField(max_length=100, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        """
        Optional: validate fields depending on insurance_type.
        """
        from django.core.exceptions import ValidationError

        if self.insurance_type == "RX":
            required = ["insurance_carrier", "group_id", "patient_id_rx", "bin", "pcn"]
        elif self.insurance_type == "PIP":
            required = ["insurance_carrier", "policy_number"]
        elif self.insurance_type == "WC":
            required = ["claim_number", "date_of_injury"]
        else:
            required = []

        errors = {}
        for field in required:
            if not getattr(self, field):
                errors[field] = "This field is required."

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        # Force validation before every save database commit
        self.full_clean() 
        super().save(*args, **kwargs)

    def get_info(self):
        fields = {
            "insurance_type": self.insurance_type,
            "insurance_carrier": self.insurance_carrier,
            "carrier_phone": self.carrier_phone,
        }
        if self.insurance_type == "RX":
            fields = fields | {
                "patient_id_rx": self.patient_id_rx,
                "group_id": self.group_id,
                "bin": self.bin,
                "pcn": self.pcn,
            }   
        if self.insurance_type == "PIP":
            fields = fields | {
                "adjuster_name": self.adjuster_name,
                "adjuster_phone": self.adjuster_phone,
                "policy_number": self.policy_number,
                "claim_number": self.claim_number,
                "date_of_accident": self.date_of_accident,
            }
        if self.insurance_type == "WC":
            fields = fields | {
                "adjuster_name": self.adjuster_name,
                "adjuster_phone": self.adjuster_phone,
                "date_of_injury": self.date_of_injury,
                "employer_name": self.employer_name,
            }

        return fields
""" Patient Insurance Information """

class MedicalHistory(models.Model):
    patient = models.ForeignKey(PatientInfo, on_delete=models.CASCADE, related_name='medical_histories')
    condition = models.CharField(max_length=100)
    diagnosis_date = models.DateField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.condition} for {self.patient.first_name} {self.patient.last_name}"
    

class HealthRecord(models.Model):
    patient = models.ForeignKey(PatientInfo, on_delete=models.CASCADE, related_name='HealthRecords')
    record_type = models.CharField(max_length=100, choices=[
        ('Medical Conditions', 'Medical Conditions'),
        ('Allergies', 'Allergies'),
        ('Surgeries', 'Surgeries'),
        ('Medications', 'Medications'),
        ('Other', 'Other'), 

    ])
    record_date = models.DateField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.record_type} for {self.patient.first_name} {self.patient.last_name}"

class Medication(models.Model):
    patient = models.ForeignKey(PatientInfo, on_delete=models.CASCADE, related_name='medications')
    medication = models.CharField(max_length=100)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.medication} for {self.patient.first_name} {self.patient.last_name}"

class Allergy(models.Model):
    patient = models.ForeignKey(PatientInfo, on_delete=models.CASCADE, related_name='allergies')
    allergen = models.CharField(max_length=100)
    reaction = models.TextField(blank=True, null=True)
    severity = models.CharField(max_length=50, choices=[
        ('Mild', 'Mild'),
        ('Moderate', 'Moderate'),
        ('Severe', 'Severe'),
    ], blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.allergen} allergy for {self.patient.first_name} {self.patient.last_name}"

class Surgery(models.Model):
    patient = models.ForeignKey(PatientInfo, on_delete=models.CASCADE, related_name='surgeries')
    surgery_name = models.CharField(max_length=100)
    surgery_date = models.DateField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.surgery_name} for {self.patient.first_name} {self.patient.last_name}"

class PatientFamilyHistory(models.Model):
    """Model to store family medical history for a patient.
    """
    patient = models.ForeignKey(PatientInfo, on_delete=models.CASCADE, related_name='family_histories')
    asthama = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    bleeding_tendency = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    cancer = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    colitis = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    depression = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    diabetes = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    epilepsy = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    heart_attack = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    high_blood_pressure = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    kidney_disease = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    leukemia = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    migraine = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    schizophrenia = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    stomach_ulcers = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    stroke = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')   
    suicide = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')
    tuberculosis = models.CharField(max_length=20, choices=[('None', 'None'), ('Unknown', 'Unknown'), ('Yes', 'Yes')], default='Unknown')  



class ChoiceSet(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Choice(models.Model):
    choice_set = models.ForeignKey(
        ChoiceSet,
        on_delete=models.CASCADE,
        related_name="choices"
    )

    text = models.CharField(max_length=100)
    order = models.PositiveIntegerField(default=1)
    icd_code = models.CharField(max_length=50, blank=True, null=True)
    class Meta:
        ordering = ["order"]
        unique_together = ("choice_set", "text")

    def __str__(self):
        return self.text


class Condition(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=30, unique=True)
    icd_code = models.CharField(max_length=50, blank=True, null=True)

    def __str__(self):
        return self.name


class PatientCondition(models.Model):
    patient = models.ForeignKey(
        PatientIntake,
        on_delete=models.CASCADE,
        related_name="requested_conditions"
    )

    condition = models.ForeignKey(
        Condition,
        on_delete=models.CASCADE,
        related_name="patients"
    )

    requested = models.BooleanField(default=False)
    denied_by_doctor = models.BooleanField(default=False)
    denied_reason = models.TextField(blank=True, null=True)
    
    class Meta:
        unique_together = ("patient", "condition")


class ConditionQuestion(models.Model):

    TEXT = "text"
    YES_NO = "yes_no"
    NUMBER = "number"
    DATE = "date"
    SINGLE_CHOICE = "single_choice"
    MULTIPLE_CHOICE = "multiple_choice"

    QUESTION_TYPES = [
        (TEXT, "Text"),
        (YES_NO, "Yes / No"),
        (NUMBER, "Number"),
        (DATE, "Date"),
        (SINGLE_CHOICE, "Single Choice"),
        (MULTIPLE_CHOICE, "Multiple Choice"),
    ]

    condition = models.ForeignKey(
        Condition,
        on_delete=models.CASCADE,
        related_name="questions"
    )

    question = models.TextField()

    question_type = models.CharField(
        max_length=30,
        choices=QUESTION_TYPES
    )

    # Only used for choice questions
    choice_set = models.ForeignKey(
        ChoiceSet,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="questions"
    )

    required = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=1)
    show_when = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="dependent_questions"
    )
    show_when_other = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="dependent_questions_other")        
    
    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.question


class PatientAnswer(models.Model):
    patient = models.ForeignKey(
        PatientIntake,
        on_delete=models.CASCADE,
        related_name="answers"
    )

    question = models.ForeignKey(
        ConditionQuestion,
        on_delete=models.CASCADE,
        related_name="answers"
    )

    text_answer = models.TextField(blank=True, null=True)
    number_answer = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True
    )
    boolean_answer = models.BooleanField(blank=True, null=True)
    date_answer = models.DateField(blank=True, null=True)

    class Meta:
        unique_together = ("patient", "question")


class PatientAnswerChoice(models.Model):
    answer = models.ForeignKey(
        PatientAnswer,
        on_delete=models.CASCADE,
        related_name="selected_choices"
    )

    choice = models.ForeignKey(
        Choice,
        on_delete=models.CASCADE,
        related_name="selected_answers"
    )

    class Meta:
        unique_together = ("answer", "choice")



auditlog.register(PatientInfo)
auditlog.register(PatientIntake)
auditlog.register(Insurance)
auditlog.register(MedicalHistory)
auditlog.register(HealthRecord)
auditlog.register(PatientFamilyHistory)
auditlog.register(PatientCondition)
auditlog.register(PatientAnswer)
auditlog.register(PatientAnswerChoice)
