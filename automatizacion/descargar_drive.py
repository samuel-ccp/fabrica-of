"""PROPUESTA (sin probar) — Descarga una carpeta de Drive (con subcarpetas) usando una cuenta de servicio.
La cuenta de servicio debe tener acceso de lector a la unidad compartida. Uso: descargar_drive.py <folderId> <destino>"""
import io,json,os,sys
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
cred=service_account.Credentials.from_service_account_info(json.loads(os.environ['GDRIVE_SA_JSON']),scopes=['https://www.googleapis.com/auth/drive.readonly'])
drv=build('drive','v3',credentials=cred)
def bajar(fid,dst):
    os.makedirs(dst,exist_ok=True);tok=None
    while True:
        r=drv.files().list(q=f"'{fid}' in parents and trashed=false",supportsAllDrives=True,includeItemsFromAllDrives=True,fields='nextPageToken,files(id,name,mimeType)',pageToken=tok).execute()
        for f in r['files']:
            if f['mimeType']=='application/vnd.google-apps.folder': bajar(f['id'],os.path.join(dst,f['name']))
            elif f['name'].lower().endswith('.pdf'):
                with io.FileIO(os.path.join(dst,f['name']),'wb') as h:
                    dl=MediaIoBaseDownload(h,drv.files().get_media(fileId=f['id'],supportsAllDrives=True));done=False
                    while not done: _,done=dl.next_chunk()
        tok=r.get('nextPageToken')
        if not tok: break
bajar(sys.argv[1],sys.argv[2])
