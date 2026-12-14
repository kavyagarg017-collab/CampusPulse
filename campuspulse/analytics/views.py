
# ==========================================
# CAMPUSPULSE - VIEWS.PY
# FDS UNITS 1 TO 5
# ==========================================

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use('Agg')

import matplotlib.pyplot as plt
import seaborn as sns

from pathlib import Path

from .models import Student, AcademicRecord, Attendance
from .forms import StudentForm


# ==========================================
# UNIT 3 - DJANGO DASHBOARD
# ==========================================

@login_required
def dashboard(request):

    total_students = Student.objects.count()

    context = {
        'total_students': total_students,
    }

    return render(request, 'analytics/dashboard.html', context)


# ==========================================
# STUDENT CRUD OPERATIONS
# ==========================================

@login_required
def student_list(request):

    students = Student.objects.all()

    return render(
        request,
        'analytics/student_list.html',
        {'students': students}
    )


@login_required
def student_add(request):

    form = StudentForm(request.POST or None)

    if form.is_valid():
        form.save()
        messages.success(request, 'Student added successfully!')
        return redirect('student_list')

    return render(
        request,
        'analytics/student_form.html',
        {'form': form, 'title': 'Add Student'}
    )


@login_required
def student_edit(request, pk):

    student = get_object_or_404(Student, pk=pk)

    form = StudentForm(
        request.POST or None,
        instance=student
    )

    if form.is_valid():
        form.save()
        messages.success(request, 'Student updated successfully!')
        return redirect('student_list')

    return render(
        request,
        'analytics/student_form.html',
        {'form': form, 'title': 'Edit Student'}
    )


@login_required
def student_delete(request, pk):

    student = get_object_or_404(Student, pk=pk)

    if request.method == 'POST':
        student.delete()
        messages.success(request, 'Student deleted successfully!')
        return redirect('student_list')

    return render(
        request,
        'analytics/confirm_delete.html',
        {'student': student}
    )


# ==========================================
# UNIT 1, 4, 5 - DATA ANALYTICS DASHBOARD
# ==========================================

@login_required
def analytics_dashboard(request):

    students = Student.objects.all()

    records = list(
        AcademicRecord.objects.select_related('student')
    )

    attendance = list(
        Attendance.objects.select_related('student')
    )

    # ======================================
    # CREATE ORIGINAL PANDAS DATAFRAME
    # ======================================

    data = []

    for record in records:

        data.append({
            'Student': record.student.name,
            'Department': record.student.department,
            'Semester': record.semester,
            'Maths': record.maths,
            'Python': record.python,
            'Statistics': record.statistics,
            'Assignment': record.assignment,
            'Average': record.average
        })

    df = pd.DataFrame(data)

    # ======================================
    # DATA PREPROCESSING - PANDAS
    # ======================================

    # Keep original data unchanged
    cleaned_df = df.copy()

    # Record count before cleaning
    records_before = len(cleaned_df)

    # 1. Detect missing values
    missing_values = int(
        cleaned_df.isnull().sum().sum()
    )

    # 2. Detect and remove duplicate records
    duplicates_removed = int(
        cleaned_df.duplicated().sum()
    )

    cleaned_df = cleaned_df.drop_duplicates()

    # 3. Handle missing numerical values
    numeric_columns = cleaned_df.select_dtypes(
        include=['number']
    ).columns

    for column in numeric_columns:

        if cleaned_df[column].isnull().any():

            column_mean = cleaned_df[column].mean()

            if pd.notna(column_mean):
                cleaned_df[column] = cleaned_df[column].fillna(
                    column_mean
                )

    # 4. Handle missing categorical values
    categorical_columns = cleaned_df.select_dtypes(
        include=['object']
    ).columns

    for column in categorical_columns:

        cleaned_df[column] = cleaned_df[column].fillna(
            'Unknown'
        )

    # 5. Data type conversion
    if not cleaned_df.empty:

        cleaned_df['Semester'] = pd.to_numeric(
            cleaned_df['Semester'],
            errors='coerce'
        )

    # 6. Validate marks between 0 and 100
    marks_columns = [
        'Maths',
        'Python',
        'Statistics',
        'Assignment'
    ]

    invalid_marks = 0

    for column in marks_columns:

        if column in cleaned_df.columns:

            cleaned_df[column] = pd.to_numeric(
                cleaned_df[column],
                errors='coerce'
            )

            invalid_marks += int(
                (
                    (cleaned_df[column] < 0) |
                    (cleaned_df[column] > 100)
                ).sum()
            )

            # Correct values outside the valid range
            cleaned_df[column] = cleaned_df[column].clip(
                lower=0,
                upper=100
            )

    # 7. Recalculate average after cleaning
    if not cleaned_df.empty:

        cleaned_df['Average'] = cleaned_df[
            ['Maths', 'Python', 'Statistics']
        ].mean(axis=1).round(2)

    # 8. Outlier detection using IQR
    outlier_count = 0

    if not cleaned_df.empty:

        q1 = cleaned_df['Average'].quantile(0.25)
        q3 = cleaned_df['Average'].quantile(0.75)

        iqr = q3 - q1

        lower_limit = q1 - 1.5 * iqr
        upper_limit = q3 + 1.5 * iqr

        outlier_count = int(
            (
                (cleaned_df['Average'] < lower_limit) |
                (cleaned_df['Average'] > upper_limit)
            ).sum()
        )

    # 9. Min-Max normalization
    if not cleaned_df.empty:

        minimum = cleaned_df['Average'].min()
        maximum = cleaned_df['Average'].max()

        if maximum != minimum:

            cleaned_df['Normalized_Average'] = (
                (cleaned_df['Average'] - minimum) /
                (maximum - minimum)
            ).round(2)

        else:

            cleaned_df['Normalized_Average'] = 0.0

    else:

        cleaned_df['Normalized_Average'] = pd.Series(
            dtype=float
        )

    # Preprocessing summary
    preprocessing_summary = {
        'missing_values': missing_values,
        'duplicates_removed': duplicates_removed,
        'invalid_marks': invalid_marks,
        'outliers_detected': outlier_count,
        'records_before': records_before,
        'records_after': len(cleaned_df),
    }

    # ======================================
    # UNIT 1 - NUMPY ANALYSIS
    # ======================================

    marks = cleaned_df['Average'].to_numpy(dtype=float)

    average_marks = (
        round(float(np.mean(marks)), 2)
        if len(marks) else 0
    )

    highest_marks = (
        round(float(np.max(marks)), 2)
        if len(marks) else 0
    )

    lowest_marks = (
        round(float(np.min(marks)), 2)
        if len(marks) else 0
    )

    std_deviation = (
        round(float(np.std(marks)), 2)
        if len(marks) else 0
    )

    median_marks = (
        round(float(np.median(marks)), 2)
        if len(marks) else 0
    )

    total_marks = round(float(np.sum(marks)), 2)

    # Array reshaping
    marks_2d = marks.reshape(-1, 1)

    # Random number generation
    random_numbers = np.random.randint(1, 100, 5)

    # Linear algebra
    matrix = np.array([[1, 2], [3, 4]])

    matrix_determinant = round(
        float(np.linalg.det(matrix)), 2
    )

    # ======================================
    # UNIT 4 - PANDAS DATA ANALYSIS
    # ======================================

    if not cleaned_df.empty:

        # Descriptive statistics
        description = cleaned_df[
            ['Maths', 'Python', 'Statistics', 'Average']
        ].describe().round(2).to_dict()

        # Filtering
        high_performers = cleaned_df[
            cleaned_df['Average'] >= 75
        ]

        # Sorting
        sorted_students = cleaned_df.sort_values(
            by='Average',
            ascending=False
        )

        # Grouping
        department_analysis = cleaned_df.groupby(
            'Department'
        )['Average'].mean().round(2).to_dict()

        # Subject averages
        subject_average = cleaned_df[
            ['Maths', 'Python', 'Statistics']
        ].mean().round(2).to_dict()

        # Pivot table
        pivot_data = pd.pivot_table(
            cleaned_df,
            index='Semester',
            values='Average',
            aggfunc='mean'
        ).round(2).to_dict()

    else:

        description = {}

        high_performers = pd.DataFrame()

        sorted_students = pd.DataFrame()

        department_analysis = {}

        subject_average = {}

        pivot_data = {}

    # ======================================
    # ATTENDANCE ANALYSIS
    # ======================================

    attendance_data = [
        item.percentage for item in attendance
    ]

    average_attendance = (
        round(float(np.mean(attendance_data)), 2)
        if attendance_data else 0
    )

    # ======================================
    # UNIT 5 - MATPLOTLIB AND SEABORN
    # ======================================

    chart_directory = (
        Path(settings.BASE_DIR) / 'static' / 'css'
    )

    chart_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    if not cleaned_df.empty:

        # GRAPH 1 - STUDENT PERFORMANCE

        plt.figure(figsize=(8, 5))

        sns.barplot(
            data=cleaned_df,
            x='Student',
            y='Average'
        )

        plt.title('Student Academic Performance')
        plt.xticks(rotation=30)
        plt.tight_layout()

        plt.savefig(
            chart_directory / 'performance.png'
        )

        plt.close()

        # GRAPH 2 - SUBJECT COMPARISON

        plt.figure(figsize=(8, 5))

        subject_data = cleaned_df[
            ['Maths', 'Python', 'Statistics']
        ].mean()

        sns.barplot(
            x=subject_data.index,
            y=subject_data.values
        )

        plt.title('Subject-wise Average Marks')
        plt.ylabel('Average Marks')
        plt.tight_layout()

        plt.savefig(
            chart_directory / 'subjects.png'
        )

        plt.close()

        # GRAPH 3 - HISTOGRAM

        plt.figure(figsize=(8, 5))

        sns.histplot(
            data=cleaned_df,
            x='Average',
            bins=5,
            kde=len(cleaned_df) > 1
        )

        plt.title('Student Marks Distribution')
        plt.xlabel('Average Marks')
        plt.tight_layout()

        plt.savefig(
            chart_directory / 'distribution.png'
        )

        plt.close()

        # GRAPH 4 - CORRELATION HEATMAP

        plt.figure(figsize=(8, 5))

        correlation = cleaned_df[
            ['Maths', 'Python', 'Statistics']
        ].corr()

        sns.heatmap(
            correlation,
            annot=True,
            cmap='coolwarm',
            vmin=-1,
            vmax=1
        )

        plt.title('Subject Correlation Heatmap')
        plt.tight_layout()

        plt.savefig(
            chart_directory / 'heatmap.png'
        )

        plt.close()

    # GRAPH 5 - ATTENDANCE PIE CHART

    if attendance_data:

        present = max(
            0,
            min(100, average_attendance)
        )

        absent = 100 - present

        plt.figure(figsize=(6, 6))

        plt.pie(
            [present, absent],
            labels=['Present', 'Absent'],
            autopct='%1.1f%%'
        )

        plt.title('Attendance Analysis')
        plt.tight_layout()

        plt.savefig(
            chart_directory / 'attendance.png'
        )

        plt.close()

    # ======================================
    # FINAL DASHBOARD CONTEXT
    # ======================================

    context = {

        # Django
        'total_students': students.count(),

        # NumPy
        'average_marks': average_marks,
        'highest_marks': highest_marks,
        'lowest_marks': lowest_marks,
        'std_deviation': std_deviation,
        'median_marks': median_marks,
        'total_marks': total_marks,
        'random_numbers': random_numbers.tolist(),
        'matrix_determinant': matrix_determinant,

        # Pandas
        'subject_average': subject_average,
        'department_analysis': department_analysis,
        'descriptive_stats': description,
        'high_performers': high_performers.to_dict('records'),
        'sorted_students': sorted_students.to_dict('records'),
        'pivot_data': pivot_data,

        # Preprocessing
        'preprocessing_summary': preprocessing_summary,
        'cleaned_data': cleaned_df.to_dict('records'),

        # Attendance
        'average_attendance': average_attendance,

        # Graphs
        'has_records': not cleaned_df.empty,
        'has_attendance': bool(attendance_data),
    }

    return render(
        request,
        'analytics/analytics_dashboard.html',
        context
    )
