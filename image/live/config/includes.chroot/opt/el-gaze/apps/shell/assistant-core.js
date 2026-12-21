/* Local, deterministic EL gaze help. No network, telemetry, model, or system-command execution. */
(function (root) {
  'use strict';
  const knowledge = [
    { keys: ['install', 'setup', 'package', 'security tools', 'terminal tools'], answer: 'To review optional Debian tool bundles in EL Terminal, run: el-gaze setup list. To install the starter security bundle, run: el-gaze setup install security-basics. The command shows packages and asks before installing. It is not the full MasterPeon suite.' },
    { keys: ['archive search', 'wayback', 'archived page'], answer: 'EL Archive Search can query Internet Archive snapshots after you explicitly consent to send the entered URL to web.archive.org.' },
    { keys: ['map query', 'openstreetmap', 'nominatim'], answer: 'EL Map Query can search public OpenStreetMap place data after you consent to send the query text to Nominatim. It returns geocoding results, not an interactive map.' },
    { keys: ['privacy audit', 'audit saved page', 'html audit'], answer: 'EL Privacy Audit can inspect a saved HTML file locally from EL Research Suite. It checks a few source-level indicators only; it does not execute the page or inspect live traffic/cookies.' },
    { keys: ['metadata inspector', 'inspect metadata', 'metadata inspection'], answer: 'Local metadata inspection is available in EL Research Suite. In EL Terminal, install the research-local bundle then run: el-gaze research metadata /path/to/image.jpg. The file is read locally and is not uploaded.' },
    { keys: ['flight monitor', 'radio monitor', 'signal map', 'web inspector', 'privacy audit', 'canary', 'cloud exposure'], answer: 'These EL Research Suite modules are still planned; live research providers are not connected yet.' },
    { keys: ['research', 'image match', 'metadata', 'forensics'], answer: 'Local EL Research tools now include metadata inspection, image characteristics/SHA-256, and a two-image difference-hash comparison. These run in this browser on selected local files; their results are not proof of image authenticity or origin.' },
    { keys: ['assistant', 'voice', 'microphone', 'ai model', 'cloud ai'], answer: 'This help assistant works locally with built-in EL gaze guidance. Voice input/output, wake word, local AI models, and cloud AI providers are not connected in this build.' },
    { keys: ['note', 'notepad'], answer: 'Open EL Notepad from the app list. Notes are stored in this browser on this device. Use the save/download control to export a text file.' },
    { keys: ['word', 'document', 'writer'], answer: 'Open EL Word from the app list. The current prototype supports local editing and text/HTML export; DOCX compatibility is not implemented.' },
    { keys: ['excel', 'spreadsheet', 'formula', 'csv'], answer: 'Open EL Excel from the app list. The prototype supports editable cells, basic arithmetic and SUM formulas, and CSV export; XLSX compatibility is not implemented.' },
    { keys: ['privacy', 'data', 'network', 'sent'], answer: 'This help lookup runs locally in the shell and sends no question to a server. It does not access files, microphone, camera, screen, or terminal commands.' },
    { keys: ['masterpeon', 'master peon', 'penetration', 'nmap'], answer: 'The native security-basics bundle offers a subset of terminal tools. It does not install or integrate the full MasterPeon application. Use security tools only on systems you own or are authorized to test.' },
    { keys: ['openultron', 'ultron'], answer: 'OpenUltron has not been installed or integrated into EL gaze. Its upstream Linux/macOS-compatible components and Windows-only desktop features need separate review and implementation.' }
  ];
  function answer(query) {
    const q = String(query || '').normalize('NFKD').toLowerCase().replace(/[^a-z0-9\s-]/g, ' ').replace(/\s+/g, ' ').trim();
    if (!q) return 'Type a question about EL gaze apps, setup, or current capabilities.';
    let best = null, score = 0;
    for (const entry of knowledge) {
      const hits = entry.keys.reduce((n, key) => n + (q.includes(key) ? Math.max(1, key.split(' ').length) : 0), 0);
      if (hits > score) { best = entry; score = hits; }
    }
    return best ? best.answer : 'I do not have a verified local answer for that yet. Try asking about setup, terminal tools, Research Suite, privacy, Notepad, Word, or Excel.';
  }
  root.ELGazeHelp = { answer };
  if (typeof module !== 'undefined' && module.exports) module.exports = root.ELGazeHelp;
})(typeof globalThis !== 'undefined' ? globalThis : this);
