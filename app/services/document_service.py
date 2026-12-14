import html
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from fpdf import FPDF
from fpdf.enums import XPos, YPos

from app.services.resume_data_service import DEFAULT_SECTION_ORDER, normalize_resume_data


EXPORT_SECTIONS = ('summary', 'education', 'skills', 'projects', 'experience', 'certifications', 'achievements')


def _ordered_sections(section_order):
    source = section_order if isinstance(section_order, list) and section_order else DEFAULT_SECTION_ORDER
    ordered = []
    for section in source:
        if section in EXPORT_SECTIONS and section not in ordered:
            ordered.append(section)
    return ordered


def _data(resume_data):
    return normalize_resume_data(resume_data)


def _template(template):
    template = template if isinstance(template, dict) else {}
    config = template.get('config') if isinstance(template.get('config'), dict) else {}
    return {
        'layout': template.get('layout') or 'ats-classic',
        'accent': config.get('accent') or '#147d78',
        'font': config.get('font') or 'Arial',
    }


def _hex_rgb(value):
    value = value.lstrip('#')
    if len(value) != 6:
        return (20, 125, 120)
    return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))


def _pdf_font(name):
    return {
        'Georgia': 'Times',
        'Manrope': 'Helvetica',
        'Inter': 'Helvetica',
        'Arial': 'Helvetica',
    }.get(name, 'Helvetica')


def _joined(values):
    return ' | '.join(str(value).strip() for value in values if value and str(value).strip())


def _add_docx_hyperlink(paragraph, text, url):
    relationship_id = paragraph.part.relate_to(
        url,
        'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',
        is_external=True,
    )
    hyperlink = OxmlElement('w:hyperlink')
    hyperlink.set(qn('r:id'), relationship_id)
    run = OxmlElement('w:r')
    run_properties = OxmlElement('w:rPr')
    color = OxmlElement('w:color')
    color.set(qn('w:val'), '147D78')
    underline = OxmlElement('w:u')
    underline.set(qn('w:val'), 'single')
    run_properties.append(color)
    run_properties.append(underline)
    run.append(run_properties)
    text_node = OxmlElement('w:t')
    text_node.text = text
    run.append(text_node)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def generate_docx(resume_data: dict, output_path: str, template=None, section_order=None) -> str:
    data = _data(resume_data)
    template = _template(template)
    personal = data['personal']
    document = Document()
    section = document.sections[0]
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(0.65)
    section.bottom_margin = Inches(0.65)
    section.left_margin = Inches(0.72)
    section.right_margin = Inches(0.72)
    layout = template['layout']
    if layout in {'executive', 'elite', 'creative'}:
        section.left_margin = Inches(0.82)
        section.right_margin = Inches(0.82)
    elif layout in {'minimalist', 'ats-classic', 'harvard', 'starter'}:
        section.left_margin = Inches(0.68)
        section.right_margin = Inches(0.68)

    styles = document.styles
    styles['Normal'].font.name = template['font']
    styles['Normal'].font.size = Pt(10)
    styles['Normal'].font.color.rgb = RGBColor(31, 41, 55)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title.add_run(personal['name'] or 'Your Name')
    title_run.bold = True
    title_run.font.size = Pt(21 if layout == 'minimalist' else 27 if layout == 'developer' else 25 if layout in {'executive', 'elite'} else 23)
    title_run.font.color.rgb = RGBColor(15, 23, 42)
    if layout in {'creative', 'developer'}:
        title_run.font.color.rgb = RGBColor(*_hex_rgb(template['accent']))
    if layout in {'harvard', 'ats-classic'}:
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif layout == 'creative':
        title.alignment = WD_ALIGN_PARAGRAPH.LEFT

    if personal.get('profile_image'):
        try:
            photo_path = personal['profile_image']
            if photo_path.startswith('/static/'):
                photo_path = os.path.join(os.getcwd(), photo_path.lstrip('/').replace('/', os.sep))
            if os.path.exists(photo_path):
                photo_paragraph = document.add_paragraph()
                photo_paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                photo_paragraph.add_run().add_picture(photo_path, width=Inches(0.82))
        except Exception:
            pass

    if personal.get('professional_headline'):
        headline = document.add_paragraph()
        headline.alignment = WD_ALIGN_PARAGRAPH.CENTER
        headline_run = headline.add_run(personal['professional_headline'])
        headline_run.bold = True
        headline_run.font.color.rgb = RGBColor(*_hex_rgb(template['accent']))

    contact = document.add_paragraph()
    contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    contact.add_run(_joined([
        personal['email'],
        personal['phone'],
        personal['location'],
    ]))
    for label, url in (
        ('LinkedIn', personal['linkedin']),
        ('GitHub', personal['github']),
        ('Portfolio', personal['website']),
    ):
        if url:
            contact.add_run(' | ')
            _add_docx_hyperlink(contact, label, url)

    content = document

    def add_heading(text):
        heading = content.add_paragraph(text, style='Heading 1')
        heading.paragraph_format.space_before = Pt(10)
        heading.paragraph_format.space_after = Pt(4)
        heading.runs[0].font.color.rgb = RGBColor(*_hex_rgb(template['accent']))
        if layout in {'minimalist', 'harvard', 'starter'}:
            heading.runs[0].font.size = Pt(11)
        elif layout == 'developer':
            heading.runs[0].font.size = Pt(13)

    def add_bullet(text):
        if text:
            content.add_paragraph(text, style='List Bullet')

    def render_summary():
        if data['summary']:
            add_heading('Professional Summary')
            content.add_paragraph(data['summary'])

    def render_education():
        if data['education']:
            add_heading('Education')
            for item in data['education']:
                paragraph = content.add_paragraph()
                paragraph.add_run(item['degree'] or item['institution_name']).bold = True
                if item['institution_name']:
                    paragraph.add_run(f" | {item['institution_name']}")
                meta = _joined([
                    item['department'],
                    item['start_year'],
                    item['end_year'],
                    item['cgpa_or_percentage'],
                ])
                if meta:
                    content.add_paragraph(meta)
                add_bullet(item['coursework'])
                add_bullet(item['academic_achievements'])

    def render_skills():
        if data['skills']:
            add_heading('Technical Skills')
            content.add_paragraph(', '.join(
                item['skill_name'] for item in data['skills'] if item['skill_name']
            ))

    def render_projects():
        if data['projects']:
            add_heading('Projects')
            for item in data['projects']:
                paragraph = content.add_paragraph()
                paragraph.add_run(item['project_name']).bold = True
                if item['role']:
                    paragraph.add_run(f" | {item['role']}")
                meta = _joined([item['duration'], item['technologies']])
                if meta:
                    content.add_paragraph(meta)
                add_bullet(item['description'])
                add_bullet(item['contributions'])
                add_bullet(item['outcomes'])
                for label, url in (('GitHub', item['github_url']), ('Live', item['live_url'])):
                    if url:
                        link_paragraph = content.add_paragraph()
                        _add_docx_hyperlink(link_paragraph, label, url)

    def render_experience():
        if data['experience']:
            add_heading('Experience')
            for item in data['experience']:
                paragraph = content.add_paragraph()
                paragraph.add_run(item['job_title'] or item['company_name']).bold = True
                if item['company_name']:
                    paragraph.add_run(f" | {item['company_name']}")
                meta = _joined([item['employment_type'], item['start_date'], item['end_date']])
                if meta:
                    content.add_paragraph(meta)
                add_bullet(item['responsibilities'])
                add_bullet(item['achievements'])
                if item['technologies']:
                    content.add_paragraph(f"Technologies: {item['technologies']}")

    def render_certifications():
        if data['certifications']:
            add_heading('Certifications')
            for item in data['certifications']:
                paragraph = content.add_paragraph()
                paragraph.add_run(item['certification_name']).bold = True
                if item['issuing_organization']:
                    paragraph.add_run(f" | {item['issuing_organization']}")
                meta = _joined([item['issue_date'], item['credential_id']])
                if meta:
                    content.add_paragraph(meta)
                if item['credential_url']:
                    link_paragraph = content.add_paragraph()
                    _add_docx_hyperlink(link_paragraph, 'Credential', item['credential_url'])

    def render_achievements():
        if data['achievements']:
            add_heading('Achievements')
            for item in data['achievements']:
                paragraph = content.add_paragraph()
                paragraph.add_run(item['achievement_title']).bold = True
                meta = _joined([item['category'], item['date'], item['organization']])
                if meta:
                    paragraph.add_run(f" | {meta}")
                add_bullet(item['description'])

    renderers = {
        'summary': render_summary,
        'education': render_education,
        'skills': render_skills,
        'projects': render_projects,
        'experience': render_experience,
        'certifications': render_certifications,
        'achievements': render_achievements,
    }
    column_sections = {
        'executive': {'education', 'skills', 'certifications'},
        'modern-tech': {'education', 'skills'},
        'creative': {'skills', 'achievements'},
        'developer': {'education', 'skills', 'certifications'},
        'elite': {'education', 'skills'},
        'global': {'education', 'skills', 'certifications'},
    }
    if layout in column_sections:
        table = document.add_table(rows=1, cols=2)
        table.autofit = False
        table.columns[0].width = Inches(2.15)
        table.columns[1].width = Inches(4.65)
        sidebar, main_column = table.rows[0].cells
        sidebar.width = Inches(2.15)
        main_column.width = Inches(4.65)
        shade = OxmlElement('w:shd')
        shade.set(qn('w:fill'), 'F1F5F9')
        sidebar._tc.get_or_add_tcPr().append(shade)
        for key in _ordered_sections(section_order):
            content = sidebar if key in column_sections[layout] else main_column
            renderers[key]()
    else:
        for key in _ordered_sections(section_order):
            content = document
            renderers[key]()

    os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
    document.save(output_path)
    return output_path


def generate_pdf(resume_data: dict, output_path: str, template=None, section_order=None) -> str:
    data = _data(resume_data)
    template = _template(template)
    accent = _hex_rgb(template['accent'])
    layout = template['layout']
    pdf_font = _pdf_font(template['font'])
    personal = data['personal']
    pdf = FPDF(orientation='P', unit='mm', format='A4')
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    columns = None

    if personal.get('profile_image'):
        photo_path = personal['profile_image']
        if photo_path.startswith('/static/'):
            photo_path = os.path.join(os.getcwd(), photo_path.lstrip('/').replace('/', os.sep))
        if os.path.exists(photo_path):
            try:
                pdf.image(photo_path, x=168, y=15, w=25, h=25)
            except Exception:
                pass

    def add_heading(text):
        pdf.set_font(pdf_font, 'B', 11 if layout in {'minimalist', 'harvard'} else 12)
        pdf.set_text_color(*accent)
        if columns is not None:
            paragraph = columns.paragraph(top_margin=2, bottom_margin=1)
            paragraph.write(text.upper())
            columns.end_paragraph()
            return
        pdf.cell(0, 8, text.upper(), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_draw_color(*accent)
        pdf.line(15, pdf.get_y(), 195, pdf.get_y())
        pdf.ln(2)

    def add_text(text, bold=False, indent=0):
        if not text:
            return
        pdf.set_text_color(31, 41, 55)
        pdf.set_font(pdf_font, 'B' if bold else '', 9.5)
        if columns is not None:
            paragraph = columns.paragraph(top_margin=0, bottom_margin=1)
            paragraph.write(str(text))
            columns.end_paragraph()
            return
        pdf.set_x(15 + indent)
        pdf.multi_cell(0, 5.2, str(text))
        pdf.ln(1)

    def add_link(label, url):
        if not url:
            return
        pdf.set_font(pdf_font, 'U', 9)
        pdf.set_text_color(*accent)
        if columns is not None:
            paragraph = columns.paragraph(top_margin=0, bottom_margin=1)
            paragraph.write(label, link=url)
            columns.end_paragraph()
        else:
            pdf.cell(0, 6, label, new_x=XPos.LMARGIN, new_y=YPos.NEXT, link=url)

    pdf.set_font(pdf_font, 'B', 21 if layout == 'minimalist' else 26 if layout in {'creative', 'developer'} else 23)
    pdf.set_text_color(*(_hex_rgb(template['accent']) if layout in {'developer', 'creative'} else (15, 23, 42)))
    header_align = 'L' if layout in {'creative', 'developer', 'global'} else 'C'
    pdf.cell(0, 11, personal['name'] or 'Your Name', new_x=XPos.LMARGIN, new_y=YPos.NEXT, align=header_align)
    if personal['professional_headline']:
        pdf.set_font(pdf_font, 'B', 10)
        pdf.set_text_color(*accent)
        pdf.cell(0, 7, personal['professional_headline'], new_x=XPos.LMARGIN, new_y=YPos.NEXT, align=header_align)
    pdf.set_font(pdf_font, '', 8.5)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(0, 6, _joined([
        personal['email'],
        personal['phone'],
        personal['location'],
    ]), new_x=XPos.LMARGIN, new_y=YPos.NEXT, align=header_align)
    for label, url in (
        ('LinkedIn', personal['linkedin']),
        ('GitHub', personal['github']),
        ('Portfolio', personal['website']),
    ):
        if url:
            pdf.cell(0, 6, label, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align=header_align, link=url)
    pdf.ln(4)

    def render_summary():
        if data['summary']:
            add_heading('Professional Summary')
            add_text(data['summary'])

    def render_education():
        if data['education']:
            add_heading('Education')
            for item in data['education']:
                add_text(_joined([
                    item['degree'],
                    item['institution_name'],
                    item['department'],
                    item['start_year'],
                    item['end_year'],
                    item['cgpa_or_percentage'],
                ]), bold=True)
                add_text(item['coursework'])
                add_text(item['academic_achievements'])

    def render_skills():
        if data['skills']:
            add_heading('Skills')
            add_text(', '.join(item['skill_name'] for item in data['skills'] if item['skill_name']))

    def render_projects():
        if data['projects']:
            add_heading('Projects')
            for item in data['projects']:
                add_text(_joined([item['project_name'], item['role'], item['duration'], item['technologies']]), bold=True)
                add_text(item['description'])
                add_text(item['contributions'])
                add_text(item['outcomes'])
                for label, url in (('GitHub', item['github_url']), ('Live', item['live_url'])):
                    add_link(label, url)

    def render_experience():
        if data['experience']:
            add_heading('Experience')
            for item in data['experience']:
                add_text(_joined([
                    item['job_title'],
                    item['company_name'],
                    item['employment_type'],
                    item['start_date'],
                    item['end_date'],
                ]), bold=True)
                add_text(item['responsibilities'])
                add_text(item['achievements'])
                if item['technologies']:
                    add_text(f"Technologies: {item['technologies']}")

    def render_certifications():
        if data['certifications']:
            add_heading('Certifications')
            for item in data['certifications']:
                add_text(_joined([
                    item['certification_name'],
                    item['issuing_organization'],
                    item['issue_date'],
                    item['credential_id'],
                ]), bold=True)
                add_link('Credential', item['credential_url'])

    def render_achievements():
        if data['achievements']:
            add_heading('Achievements')
            for item in data['achievements']:
                add_text(_joined([
                    item['achievement_title'],
                    item['category'],
                    item['date'],
                    item['organization'],
                ]), bold=True)
                add_text(item['description'])

    renderers = {
        'summary': render_summary,
        'education': render_education,
        'skills': render_skills,
        'projects': render_projects,
        'experience': render_experience,
        'certifications': render_certifications,
        'achievements': render_achievements,
    }
    column_sections = {
        'executive': {'education', 'skills', 'certifications'},
        'modern-tech': {'education', 'skills'},
        'creative': {'skills', 'achievements'},
        'developer': {'education', 'skills', 'certifications'},
        'elite': {'education', 'skills'},
        'global': {'education', 'skills', 'certifications'},
    }
    if layout in column_sections:
        ordered = _ordered_sections(section_order)
        sidebar_sections = [
            key for key in ordered
            if key in column_sections[layout] and data.get(key)
        ]
        with pdf.text_columns(ncols=2, gutter=8, l_margin=15, r_margin=15) as columns:
            for key in sidebar_sections:
                renderers[key]()
            if sidebar_sections:
                columns.new_column()
            for key in ordered:
                if key not in sidebar_sections:
                    renderers[key]()
    else:
        for key in _ordered_sections(section_order):
            renderers[key]()

    os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
    pdf.output(output_path)
    return output_path


def _html_list(items):
    return ''.join(f"<li>{html.escape(str(item))}</li>" for item in items if item)


def generate_html(resume_data: dict, output_path: str, template=None, section_order=None) -> str:
    data = _data(resume_data)
    template = _template(template)
    personal = data['personal']
    accent = template['accent']
    font = html.escape(template['font'])
    layout = html.escape(template['layout'])

    def link(label, url):
        if not url:
            return ''
        return f'<a href="{html.escape(url, quote=True)}">{html.escape(label)}</a>'

    sections = {}
    if data['summary']:
        sections['summary'] = f'<section data-section="summary"><h2>Professional Summary</h2><p>{html.escape(data["summary"])}</p></section>'

    if data['experience']:
        items = []
        for item in data['experience']:
            items.append(
                '<article>'
                f'<h3>{html.escape(item["job_title"] or item["company_name"])}</h3>'
                f'<div class="meta">{html.escape(_joined([item["company_name"], item["employment_type"], item["start_date"], item["end_date"]]))}</div>'
                f'<p>{html.escape(item["responsibilities"])}</p>'
                f'<p>{html.escape(item["achievements"])}</p>'
                '</article>'
            )
        sections['experience'] = '<section data-section="experience"><h2>Experience</h2>' + ''.join(items) + '</section>'

    if data['education']:
        items = []
        for item in data['education']:
            items.append(
                '<article>'
                f'<h3>{html.escape(item["degree"] or item["institution_name"])}</h3>'
                f'<div class="meta">{html.escape(_joined([item["institution_name"], item["department"], item["start_year"], item["end_year"], item["cgpa_or_percentage"]]))}</div>'
                f'<p>{html.escape(item["coursework"])}</p>'
                '</article>'
            )
        sections['education'] = '<section data-section="education"><h2>Education</h2>' + ''.join(items) + '</section>'

    if data['skills']:
        skills = ''.join(
            f'<span>{html.escape(item["skill_name"])}</span>'
            for item in data['skills'] if item['skill_name']
        )
        sections['skills'] = f'<section data-section="skills"><h2>Skills</h2><div class="skills">{skills}</div></section>'

    if data['projects']:
        items = []
        for item in data['projects']:
            links = ' '.join(filter(None, [
                link('GitHub', item['github_url']),
                link('Live', item['live_url']),
            ]))
            items.append(
                '<article>'
                f'<h3>{html.escape(item["project_name"])}</h3>'
                f'<div class="meta">{html.escape(_joined([item["role"], item["duration"], item["technologies"]]))}</div>'
                f'<p>{html.escape(item["description"])}</p>'
                f'<p>{html.escape(item["contributions"])}</p>'
                f'<p>{html.escape(item["outcomes"])}</p>'
                f'<div class="links">{links}</div>'
                '</article>'
            )
        sections['projects'] = '<section data-section="projects"><h2>Projects</h2>' + ''.join(items) + '</section>'

    if data['certifications']:
        items = []
        for item in data['certifications']:
            items.append(
                '<article>'
                f'<h3>{html.escape(item["certification_name"])}</h3>'
                f'<div class="meta">{html.escape(_joined([item["issuing_organization"], item["issue_date"], item["credential_id"]]))}</div>'
                f'<div class="links">{link("Credential", item["credential_url"])}</div>'
                '</article>'
            )
        sections['certifications'] = '<section data-section="certifications"><h2>Certifications</h2>' + ''.join(items) + '</section>'

    if data['achievements']:
        items = []
        for item in data['achievements']:
            items.append(
                '<article>'
                f'<h3>{html.escape(item["achievement_title"])}</h3>'
                f'<div class="meta">{html.escape(_joined([item["category"], item["date"], item["organization"]]))}</div>'
                f'<p>{html.escape(item["description"])}</p>'
                '</article>'
            )
        sections['achievements'] = '<section data-section="achievements"><h2>Achievements</h2>' + ''.join(items) + '</section>'

    contacts = ' · '.join(html.escape(value) for value in (
        personal['email'],
        personal['phone'],
        personal['location'],
    ) if value)
    photo = ''
    if personal['profile_image']:
        photo = f'<img class="profile-photo" src="{html.escape(personal["profile_image"], quote=True)}" alt="">'
    links = ' '.join(filter(None, [
        link('LinkedIn', personal['linkedin']),
        link('GitHub', personal['github']),
        link('Portfolio', personal['website']),
    ]))
    document = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>{html.escape(personal["name"] or "Resume")}</title>
  <style>
    @page {{ size: A4; margin: 16mm; }}
    body {{ margin: 0; color: #1f2937; font-family: {font}, Arial, sans-serif; font-size: 10pt; line-height: 1.45; }}
    .page {{ max-width: 210mm; min-height: 297mm; margin: auto; padding: 16mm; box-sizing: border-box; }}
    header {{ text-align: center; }}
    h1 {{ margin: 0; font-size: 24pt; }}
    .headline {{ color: {accent}; font-weight: 700; }}
    .contact, .links {{ color: #475569; margin-top: 7px; }}
    .profile-photo {{ width: 22mm; height: 22mm; float: right; margin: 0 0 5mm 6mm; border-radius: 50%; object-fit: cover; }}
    a {{ color: {accent}; }}
    section {{ margin-top: 16px; break-inside: avoid; }}
    h2 {{ margin: 0 0 8px; padding-bottom: 4px; border-bottom: 1.5px solid {accent}; font-size: 11pt; text-transform: uppercase; }}
    article {{ margin-top: 9px; break-inside: avoid; }}
    h3 {{ margin: 0; font-size: 10pt; }}
    p {{ margin: 4px 0; }}
    .meta {{ color: #64748b; font-size: 8.5pt; }}
    .skills {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .skills span {{ padding: 4px 8px; border-radius: 999px; background: #edf3f5; }}
    .layout-executive .page, .layout-modern-tech .page, .layout-creative .page,
    .layout-developer .page, .layout-elite .page, .layout-global .page {{
      display: grid; grid-template-columns: 34% 1fr; column-gap: 9mm; align-content: start;
    }}
    .page > header {{ grid-column: 1 / -1; }}
    .layout-executive [data-section="education"], .layout-executive [data-section="skills"],
    .layout-executive [data-section="certifications"], .layout-modern-tech [data-section="education"],
    .layout-modern-tech [data-section="skills"], .layout-developer [data-section="education"],
    .layout-developer [data-section="skills"], .layout-elite [data-section="education"],
    .layout-elite [data-section="skills"], .layout-global [data-section="education"],
    .layout-global [data-section="skills"], .layout-creative [data-section="skills"],
    .layout-creative [data-section="achievements"] {{ grid-column: 1; }}
    .layout-executive [data-section="summary"], .layout-executive [data-section="experience"],
    .layout-executive [data-section="projects"], .layout-executive [data-section="achievements"],
    .layout-modern-tech [data-section="summary"], .layout-modern-tech [data-section="experience"],
    .layout-modern-tech [data-section="projects"], .layout-modern-tech [data-section="achievements"],
    .layout-creative [data-section="summary"], .layout-creative [data-section="experience"],
    .layout-creative [data-section="projects"], .layout-creative [data-section="education"],
    .layout-creative [data-section="certifications"], .layout-developer [data-section="summary"],
    .layout-developer [data-section="experience"], .layout-developer [data-section="projects"],
    .layout-developer [data-section="achievements"], .layout-elite [data-section="summary"],
    .layout-elite [data-section="experience"], .layout-elite [data-section="projects"],
    .layout-elite [data-section="achievements"], .layout-global [data-section="summary"],
    .layout-global [data-section="experience"], .layout-global [data-section="projects"],
    .layout-global [data-section="achievements"] {{ grid-column: 2; }}
    .layout-minimalist h1 {{ font-size: 30pt; font-weight: 400; }}
    .layout-ats-classic h1 {{ text-align: left; font-size: 21pt; }}
    .layout-harvard h1, .layout-harvard .headline, .layout-harvard .contact {{ text-align: center; }}
    .layout-harvard h2 {{ text-align: center; border: 0; }}
    .layout-starter .page {{ border-top: 12mm solid {accent}; padding-top: 10mm; }}
    .layout-elite .page {{ border: 1mm double #1c1917; padding: 14mm; }}
    .layout-global .page {{ border-right: 2mm solid {accent}; }}
    .layout-modern-tech .page {{ border-left: 3mm solid {accent}; }}
    .layout-creative .page {{ border-left: 10mm solid {accent}; padding-left: 12mm; }}
    body.layout-creative {{ border-left: 12mm solid {accent}; }}
    body.layout-developer {{ color: #e2e8f0; background: #07111f; }}
    body.layout-developer h2, body.layout-developer a {{ color: #5eead4; }}
    @media print {{ body.layout-developer {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }} }}
  </style>
</head>
<body class="layout-{layout}">
  <main class="page">
    <header>
      {photo}
      <h1>{html.escape(personal["name"] or "Your Name")}</h1>
      <div class="headline">{html.escape(personal["professional_headline"])}</div>
      <div class="contact">{contacts}</div>
      <div class="links">{links}</div>
    </header>
    {''.join(sections[key] for key in _ordered_sections(section_order) if key in sections)}
  </main>
</body>
</html>"""
    os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as file:
        file.write(document)
    return output_path


def generate_txt(resume_data: dict, output_path: str, template=None, section_order=None) -> str:
    data = _data(resume_data)
    personal = data['personal']
    lines = [
        personal['name'] or 'Your Name',
        personal['professional_headline'],
        _joined([personal['email'], personal['phone'], personal['location']]),
        _joined([personal['linkedin'], personal['github'], personal['website']]),
        '',
    ]
    section_mapping = {
        'education': ('EDUCATION', ('degree', 'institution_name', 'department', 'start_year', 'end_year', 'cgpa_or_percentage'), ('coursework', 'academic_achievements')),
        'skills': ('SKILLS', (), ()),
        'projects': ('PROJECTS', ('project_name', 'role', 'duration', 'technologies'), ('description', 'contributions', 'outcomes', 'github_url', 'live_url')),
        'experience': ('EXPERIENCE', ('job_title', 'company_name', 'employment_type', 'start_date', 'end_date'), ('responsibilities', 'achievements', 'technologies')),
        'certifications': ('CERTIFICATIONS', ('certification_name', 'issuing_organization', 'issue_date', 'credential_id', 'credential_url'), ()),
        'achievements': ('ACHIEVEMENTS', ('achievement_title', 'category', 'date', 'organization'), ('description',)),
    }
    section_mapping['summary'] = ('PROFESSIONAL SUMMARY', (), ())

    for section in _ordered_sections(section_order):
        if section == 'summary':
            if not data['summary']:
                continue
            lines.extend([section_mapping[section][0], data['summary'], ''])
            continue
        if not data[section]:
            continue
        heading, primary_fields, detail_fields = section_mapping[section]
        lines.append(heading)
        if section == 'skills':
            lines.append(', '.join(item['skill_name'] for item in data['skills'] if item['skill_name']))
        else:
            for item in data[section]:
                lines.append(_joined(item[field] for field in primary_fields))
                for field in detail_fields:
                    if item[field]:
                        lines.append(f"- {item[field]}")
        lines.append('')

    os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as file:
        file.write('\n'.join(lines).rstrip() + '\n')
    return output_path
