from app.extensions import db


class Education(db.Model):
    __tablename__ = 'education'

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey('resumes.id', ondelete='CASCADE'), nullable=False, index=True)
    college_name = db.Column(db.String(255), nullable=False)
    institution_name = db.Column(db.String(255), nullable=True)
    degree = db.Column(db.String(100), nullable=True)
    department = db.Column(db.String(255), nullable=True)
    semester = db.Column(db.String(50), nullable=True)
    start_year = db.Column(db.Integer, nullable=True)
    end_year = db.Column(db.Integer, nullable=True)
    cgpa = db.Column(db.Numeric(4, 2), nullable=True)
    cgpa_or_percentage = db.Column(db.String(50), nullable=True)
    year = db.Column(db.String(50), nullable=True)
    coursework = db.Column(db.Text, nullable=True)
    academic_achievements = db.Column(db.Text, nullable=True)

    resume = db.relationship('Resume', backref=db.backref('education', lazy=True, cascade='all, delete-orphan'))

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'resume_id': self.resume_id,
            'college_name': self.college_name,
            'institution_name': self.institution_name or self.college_name,
            'degree': self.degree,
            'department': self.department,
            'semester': self.semester,
            'start_year': self.start_year,
            'end_year': self.end_year,
            'cgpa': float(self.cgpa) if self.cgpa else None,
            'cgpa_or_percentage': self.cgpa_or_percentage,
            'year': self.year,
            'coursework': self.coursework,
            'academic_achievements': self.academic_achievements,
        }
