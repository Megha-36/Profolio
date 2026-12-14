import zipfile, re, sys
from pathlib import Path
files = [
    'Database_Design_Document.docx',
    'ER_Diagram_Document.docx',
    'Features_and_Workflow_Document.docx',
]
for name in files:
    path = Path(name)
    print(f'===== {name} =====')
    if not path.exists():
        print('MISSING')
        continue
    with zipfile.ZipFile(path) as z:
        xml = z.read('word/document.xml').decode('utf-8', errors='ignore')
        text = re.sub(r'<[^>]+>', ' ', xml)
        text = re.sub(r'\s+', ' ', text)
        text = text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
        print(text[:12000])
        print()
