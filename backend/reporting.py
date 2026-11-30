"""Dependency-free paginated PDF, CSV and JSON exports for offline deployment."""
import csv
import json
from pathlib import Path
import textwrap
from .service import now


def pdf_document(path, title, sections):
    """Produce a standard PDF 1.4 with Helvetica, bounded lines and page numbers."""
    lines = [title, 'CYBERSHIELD AI V3 | FICTIONAL SIMULATION', 'Generated UTC: '+now(), '']
    for heading, text in sections:
        lines += [str(heading).upper(), '']
        for paragraph in str(text).splitlines():
            lines.extend(textwrap.wrap(paragraph, width=92, break_long_words=True) or [''])
        lines += ['', '']
    pages = [lines[i:i+48] for i in range(0, len(lines), 48)] or [[]]
    objects = []
    def add(value):
        objects.append(value if isinstance(value, bytes) else value.encode('ascii'))
        return len(objects)
    add('<< /Type /Catalog /Pages 2 0 R >>')
    add('')
    font_id = add('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    page_ids = []
    def escaped(text):
        return text.encode('cp1252', 'replace').decode('cp1252').replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
    for number, page in enumerate(pages, 1):
        commands = ['BT /F1 10 Tf 14 TL 48 790 Td']
        for line in page:
            commands.append('('+escaped(line)+') Tj T*')
        commands += ['ET', f'BT /F1 9 Tf 48 30 Td (Educational simulator | Page {number} of {len(pages)}) Tj ET']
        stream = '\n'.join(commands).encode('cp1252')
        content_id = add(b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream')
        page_ids.append(add(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {content_id} 0 R >>'))
    objects[1] = ('<< /Type /Pages /Count '+str(len(page_ids))+' /Kids ['+' '.join(f'{i} 0 R' for i in page_ids)+'] >>').encode()
    output, offsets = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'), [0]
    for i, obj in enumerate(objects, 1):
        offsets.append(len(output))
        output += f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n'
    xref = len(output)
    output += f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'.encode()
    output += ''.join(f'{offset:010} 00000 n \n' for offset in offsets[1:]).encode()
    output += f'trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode()
    Path(path).write_bytes(output)
    return str(path)


def export_records(path, title, records):
    path = Path(path)
    if path.suffix.lower() == '.json':
        path.write_text(json.dumps(dict(title=title, generated_utc=now(), synthetic=True, records=records), indent=2), encoding='utf-8')
    elif path.suffix.lower() == '.csv':
        keys = list(dict.fromkeys(key for record in records for key in record))
        with path.open('w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, keys)
            writer.writeheader()
            for record in records:
                safe = {}
                for key, value in record.items():
                    text = json.dumps(value) if isinstance(value, (list, dict)) else str(value)
                    safe[key] = "'"+text if text.lstrip().startswith(('=', '+', '-', '@', '\t', '\r')) else text
                writer.writerow(safe)
    elif path.suffix.lower() == '.pdf':
        sections = [(f'Record {i+1}', '\n'.join(f'{k}: {json.dumps(v) if isinstance(v, (list,dict)) else v}' for k, v in record.items())) for i, record in enumerate(records)]
        pdf_document(path, title, sections or [('No records', 'No matching records are available.')])
    else:
        raise ValueError('Choose .pdf, .csv or .json')
    return str(path)
