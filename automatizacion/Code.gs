/**
 * PROPUESTA (sin probar) — Vigilante de carpetas nuevas de OF en la unidad compartida "Archivos Fabrica".
 * Corre cada 15 minutos (activador de tiempo). Cuando aparece una carpeta "OFnnn ..." con LISTADOS/ que tenga
 * el despiece (B) y el ensamble (G), le avisa a GitHub (repository_dispatch) para que corra el proceso.
 * Propiedades del script (Configuración del proyecto > Propiedades): GH_TOKEN, GH_REPO (ej. usuario/fabrica-of), DRIVE_ID.
 */
function revisarCarpetasNuevas() {
  const P = PropertiesService.getScriptProperties();
  const hechas = JSON.parse(P.getProperty('HECHAS') || '{}');
  const raiz = DriveApp.getFolderById(P.getProperty('DRIVE_ID'));
  const it = raiz.getFolders();
  while (it.hasNext()) {
    const f = it.next(), nom = f.getName();
    if (!/^OF\s*\d+/i.test(nom) || hechas[f.getId()]) continue;
    const lst = f.getFoldersByName('LISTADOS');
    if (!lst.hasNext()) continue;                       // todavía no han subido los listados
    const nombres = []; const fl = lst.next().getFiles();
    while (fl.hasNext()) nombres.push(fl.next().getName().toUpperCase());
    const tieneB = nombres.some(n => n.includes('DESPIECE')), tieneG = nombres.some(n => n.includes('ENSAMBLE'));
    if (!tieneB || !tieneG) continue;
    const r = UrlFetchApp.fetch('https://api.github.com/repos/' + P.getProperty('GH_REPO') + '/dispatches', {
      method: 'post', contentType: 'application/json', muteHttpExceptions: true,
      headers: { Authorization: 'Bearer ' + P.getProperty('GH_TOKEN'), Accept: 'application/vnd.github+json' },
      payload: JSON.stringify({ event_type: 'nueva-of', client_payload: { folderId: f.getId(), nombre: nom } })
    });
    if (r.getResponseCode() === 204) { hechas[f.getId()] = new Date().toISOString(); P.setProperty('HECHAS', JSON.stringify(hechas)); }
  }
}
function instalarActivador() { ScriptApp.newTrigger('revisarCarpetasNuevas').timeBased().everyMinutes(15).create(); }
