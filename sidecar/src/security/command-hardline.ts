// Ported from Hermes approval/detection/windows_hardline.py.
// Upstream commit f475d8c, MIT License. Python regex text translated to
// JS RegExp source (same patterns; \x85 written as \u0085). The caller
// supplies the command-position prefix, exactly as upstream: Hermes
// builds these from its own cmdpos, JARVIS passes its shell cmdpos.
// This is a detection floor only: a hit means "must ask / never auto-run",
// never an approval. JARVIS approval authority stays permission_center.
const HARDLINE_DRIVE_ROOT = /[a-z]:\/+(?:\*(?:\.\*)?)?/.source;
const HARDLINE_DRIVE_QUOTED = new RegExp(
  "[\"'](?:" + HARDLINE_DRIVE_ROOT + ")[\"'](?:(?:\\.\\.?)?\\/)*(?:\\.\\.?)?(?:\\*(?:\\.\\*)?)?(?=\\s|$|[)`;|&<>])",
).source;
const PS_RECURSE_HL = /-r(?:e(?:c(?:u(?:r(?:s(?:e)?)?)?)?)?)?\b/.source;
const PS_INCLUDE_NARROWS =
  "(?!(?!(?:[^\\r\\n;&|]*\\s)?(?:/s\\b|--(?:\\s|$)))(?:[^\\r\\n;&|#\"'`)]|\"[^\"\\n]*\"|'[^'\\n]*')*[^\\S\\r\\n]-inc[a-z]*(?::|\\s+)[\"']?(?=[^\\s,;&|\"'$`(){}@]*[^\\s,;&|\"'$`(){}@*?.])[^\\s,;&|\"'$`(){}@]+[\"']?(?!\\s*,)(?:[\\s;&|)]|$))";
const CMDLET_END = /(?![\w.\\/-])/.source;
const PS_NOT_WHATIF =
  "(?!(?=(?:[^\\r\\n;&|\"'`(){}$@#]*[^\\r\\n;&|\"'`(){}$@#\\s,])?\\s+-whatif(?:\\s|[\"']?$))(?![^\\r\\n;&|\"'`(){}$@#]*-whatif:)(?![^\\r\\n;&|]*\\s(?:clear-disk|(?:restart|stop)-computer)(?![\\w.\\/-])))";
const PS_WHATIF_GUARDED = new RegExp(
  "(?<![\\w.\\/-])(?:clear-disk|(?:restart|stop)-computer)" + CMDLET_END,
  "i",
);
const WHATIF_STATEMENT_UNGUARDED_RE = new RegExp(PS_WHATIF_GUARDED.source + PS_NOT_WHATIF, "i");
const WHATIF_OTHER_HARDLINE_RE =
  /(?<![\w.\/$-])(?:format-volume|format(?:\.com)?|remove-item|ri|rm|rd|rmdir|del|erase|mkfs(?:\.\w+)?|dd|kill|shutdown|reboot|halt|poweroff|init|telinit|systemctl)(?![\w-])/i;

/** Whether every guarded cmdlet in `command` previews: each statement naming
 * one carries its own real -WhatIf and no other destructive verb appears
 * anywhere (the -WhatIf exemption is per statement). */
export function whatifPreviewIsReal(command: string): boolean {
  if (WHATIF_OTHER_HARDLINE_RE.test(command)) {
    return false;
  }
  return !command
    .split(/[\r\n\u0085\u2028\u2029;&|]/)
    .some((s) => WHATIF_STATEMENT_UNGUARDED_RE.test(s));
}

function winCmdpos(cmdpos: string): string {
  return (
    "(?:\\r[^\\S\\r]*|" +
    cmdpos +
    ")(?:(?:[^\\s;&|\"'`]*[\\\\/])?(?:powershell|pwsh|cmd)(?:\\.exe)?" +
    "(?:[^\\S\\r\\n]+(?:-(?!f(?:i(?:le?)?)?(?:[\\s:]|$))|/)[^\\s\"']+(?:[^\\S\\r\\n]+\\w+(?=[^\\S\\r\\n]+[-/\"']))?)*[^\\S\\r\\n]+[\"']?)?"
  );
}

/** The -WhatIf-exempt rules without the exemption, keyed by description. */
export function windowsWhatifStrictPatterns(cmdpos: string): Record<string, string> {
  const win = winCmdpos(cmdpos);
  return {
    "system shutdown/reboot (PowerShell)": win + "(?:restart|stop)-computer" + CMDLET_END,
    "wipe disk (Clear-Disk)": win + "clear-disk" + CMDLET_END,
  };
}

/** Windows analogues of the shutdown / mkfs / root-rm hardline rules,
 * anchored at `cmdpos`. Returns [patternSource, description] pairs. */
export function windowsHardlinePatterns(cmdpos: string): Array<[string, string]> {
  const win = winCmdpos(cmdpos);
  return [
    [win + "(?:restart|stop)-computer" + CMDLET_END + PS_NOT_WHATIF, "system shutdown/reboot (PowerShell)"],
    [win + "format-volume" + CMDLET_END, "format filesystem (Format-Volume)"],
    [win + "format(?:\\.com)?\\s+[a-z]:", "format drive (format.com)"],
    [win + "clear-disk" + CMDLET_END + PS_NOT_WHATIF, "wipe disk (Clear-Disk)"],
    [
      win +
        "(?:remove-item|ri|rm|rd|rmdir|del|erase)\\b(?=[^\\r\\n;&|]*\\s(?:/s\\b|" +
        PS_RECURSE_HL +
        "))" +
        PS_INCLUDE_NARROWS +
        "[^\\r\\n;&|]*[\\s,](?:" +
        HARDLINE_DRIVE_QUOTED +
        "|" +
        HARDLINE_DRIVE_ROOT +
        "(?:\\s|$|[)`;|&\"'<>,]))",
      "recursive delete of drive root",
    ],
    [
      cmdpos +
        "rm\\s+" +
        PS_INCLUDE_NARROWS +
        "(?:-[^\\s]*\\s+)*(?:" +
        HARDLINE_DRIVE_QUOTED +
        "|" +
        HARDLINE_DRIVE_ROOT +
        "(?:\\s|$|[)`;|&<>]))",
      "recursive delete of drive root",
    ],
  ];
}

/** JARVIS default command-position prefix: start of input or right after a
 * statement separator. Callers with a real shell parser pass their own. */
export const DEFAULT_CMDPOS = "(?:^|[\\r\\n;&|]\\s*)";

/** Descriptions of every hardline rule the command hits. Empty = no hit;
 * a hit must raise approval and must never be auto-answered. Backslashes
 * are flattened to / first, matching upstream's Windows-path variant. */
export function detectWindowsHardline(command: string, cmdpos: string = DEFAULT_CMDPOS): string[] {
  const flat = command.replaceAll("\\", "/");
  const hits: string[] = [];
  for (const [source, description] of windowsHardlinePatterns(cmdpos)) {
    if (new RegExp(source, "i").test(flat)) hits.push(description);
  }
  return hits;
}
