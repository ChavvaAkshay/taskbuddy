from pathlib import Path
import base64,zipfile
s=Path('static')
html=(s/'index.html').read_text();css=(s/'main.css').read_text()
for n in ('400Regular.ttf','700Bold.ttf','valley.svg'):
 css=css.replace('url('+n+')','url(data:'+('font/ttf' if n.endswith('ttf') else 'image/svg+xml')+';base64,'+base64.b64encode((s/n).read_bytes()).decode()+')')
html=html.replace('<link rel=stylesheet href="/static/main.css">','<style>'+css+'</style>').replace('<script src="/static/app.js"></script>','<script>'+Path('preview.js').read_text()+'</script>')
Path('TaskBuddy-Scrapbook.html').write_text(html+'<!-- '+Path('OFL.txt').read_text().replace('--','- -')+' -->')
with zipfile.ZipFile('TaskBuddy-App.zip','w',8) as z:
 for f in ['app.py','reminders.py','scheduling.py','requirements.txt','OFL.txt']:z.write(f)
 for f in s.iterdir():z.write(f)
 assert z.testzip() is None
