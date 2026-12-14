
from django.db import models


# 1. STUDENT TABLE
class Student(models.Model):

    student_id = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    department = models.CharField(max_length=50)
    year = models.IntegerField()
    email = models.EmailField(blank=True)

    def __str__(self):
        return self.name


# 2. ACADEMIC RECORD TABLE
class AcademicRecord(models.Model):

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE
    )

    semester = models.IntegerField()
    maths = models.FloatField()
    python = models.FloatField()
    statistics = models.FloatField()
    assignment = models.FloatField()

    @property
    def average(self):
        return round(
            (self.maths + self.python + self.statistics) / 3,
            2
        )

    def __str__(self):
        return self.student.name


# 3. ATTENDANCE TABLE
class Attendance(models.Model):

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE
    )

    semester = models.IntegerField()
    classes_held = models.IntegerField()
    classes_attended = models.IntegerField()

    @property
    def percentage(self):
        if self.classes_held == 0:
            return 0

        return round(
            (self.classes_attended / self.classes_held) * 100,
            2
        )

    def __str__(self):
        return self.student.name
