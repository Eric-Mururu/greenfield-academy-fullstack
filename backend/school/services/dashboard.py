from django.db.models import Avg
from ..serializers import (
    StudentProfileSerializer,
    AssessmentResultSerializer,
    TermReportSerializer,
)
from ..models import AssessmentResult, TermReport, TermPublication


def build_dashboard(profile, params, published_only=False):
    assessments = AssessmentResult.objects.filter(student=profile).select_related('learning_area')
    reports = TermReport.objects.filter(student=profile)
    if published_only:
        published = TermPublication.objects.filter(
            is_published=True,
            grade_level=profile.current_grade,
            stream__iexact=profile.stream,
        )
        pairs = set(published.values_list('academic_year', 'term'))
        if pairs:
            assessments = assessments.filter(
                grade_level=profile.current_grade,
            ).filter(
                **{}
            )
            assessments = AssessmentResult.objects.none()
            for year, term in pairs:
                assessments = assessments | AssessmentResult.objects.filter(
                    student=profile,
                    grade_level=profile.current_grade,
                    academic_year=year,
                    term=term,
                ).select_related('learning_area')
        else:
            assessments = AssessmentResult.objects.none()

    periods_qs = assessments.values('grade_level', 'academic_year', 'term').distinct().order_by('-academic_year', '-term')
    available_periods = []
    for period in periods_qs:
        sample = assessments.filter(
            grade_level=period['grade_level'],
            academic_year=period['academic_year'],
            term=period['term'],
        ).first()
        available_periods.append({
            'grade_level': period['grade_level'],
            'grade_display': sample.get_grade_level_display() if sample else period['grade_level'],
            'academic_year': period['academic_year'],
            'term': period['term'],
            'term_display': sample.get_term_display() if sample else period['term'],
        })

    grade = params.get('grade_level')
    year = params.get('academic_year')
    term = params.get('term')
    if not (grade and year and term) and available_periods:
        latest = available_periods[0]
        grade = latest['grade_level']
        year = latest['academic_year']
        term = latest['term']

    filtered = assessments.none()
    term_report = None
    if grade and year and term:
        filtered = assessments.filter(grade_level=grade, academic_year=year, term=term)
        term_report = reports.filter(grade_level=grade, academic_year=year, term=term).first()

    counts = {'EE': 0, 'ME': 0, 'AE': 0, 'BE': 0}
    for result in filtered:
        if result.rubric_level in counts:
            counts[result.rubric_level] += 1

    progression = []
    chronological = assessments.values('grade_level', 'academic_year', 'term').distinct().order_by('academic_year', 'term')
    for period in chronological:
        items = assessments.filter(
            grade_level=period['grade_level'],
            academic_year=period['academic_year'],
            term=period['term'],
        )
        average = items.aggregate(avg=Avg('total_score'))['avg'] or 0
        sample = items.first()
        progression.append({
            'grade_level': period['grade_level'],
            'grade_display': sample.get_grade_level_display() if sample else period['grade_level'],
            'academic_year': period['academic_year'],
            'term': period['term'],
            'term_display': sample.get_term_display() if sample else period['term'],
            'average_score': round(float(average), 1),
            'overall_rubric': AssessmentResult.compute_rubric(float(average)),
            'ee_count': items.filter(rubric_level='EE').count(),
            'me_count': items.filter(rubric_level='ME').count(),
            'ae_count': items.filter(rubric_level='AE').count(),
            'be_count': items.filter(rubric_level='BE').count(),
        })

    return {
        'student': StudentProfileSerializer(profile).data,
        'selected_period': {
            'grade_level': grade,
            'academic_year': int(year) if year else None,
            'term': term,
        },
        'available_periods': available_periods,
        'rubric_summary': counts,
        'results': AssessmentResultSerializer(filtered, many=True).data,
        'term_report': TermReportSerializer(term_report).data if term_report else None,
        'progression': progression,
    }
