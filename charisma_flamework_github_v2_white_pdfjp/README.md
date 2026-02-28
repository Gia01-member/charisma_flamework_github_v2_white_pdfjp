# Charisma FlameWork (v2)

Improvements:
- Better waiting/loader UI on result page (during chart render)
- Layout: Left (result + chart) / Right (roadmap)
- PDF download button (server-generated via reportlab)

## Deploy (Render)
Build: `pip install -r requirements.txt`
Start: `gunicorn wsgi:app`


## PDF Japanese font
This version uses ReportLab CID font `HeiseiKakuGo-W5` so Japanese does not render as ■ on Render/Linux.
