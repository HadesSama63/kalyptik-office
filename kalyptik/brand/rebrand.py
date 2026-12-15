#!/usr/bin/env python3
"""Renomme Euro-Office en Kalyptik Office dans les sources, au moment du build.

Chaque règle remplace un texte précis dans un fichier précis. Si Euro-Office
modifie une de ces lignes dans une mise à jour, le script s'arrête avec un
message clair (règle introuvable) au lieu de produire une version à moitié
renommée. Idempotent : une règle déjà appliquée est ignorée.

    python3 kalyptik/brand/rebrand.py            # appliquer
    python3 kalyptik/brand/rebrand.py --check    # vérifier sans modifier

Ce qui ne change PAS, volontairement :
- les mentions de copyright d'Ascensio System SIA (obligation de la licence AGPL) ;
- le nom de l'exécutable (DesktopEditors) et l'identifiant d'association « ASC.Editors »,
  sur lesquels reposent les mises à jour et les associations de fichiers ;
- le protocole « oo-office:// » utilisé par les connecteurs cloud (Nextcloud…).
Le site affiché (fenêtre « À propos », installeur Windows) est SITE.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SUITE = "Kalyptik Office"
SITE = "https://kalyptik.com"

DEFINES = "desktop-apps/win-linux/src/defines.h"
VERSION = "desktop-apps/win-linux/src/version.h"
INNO = "desktop-apps/package/inno/defines.iss"
INNO_COMMON = "desktop-apps/package/inno/common.iss"
INNO_CODE = "desktop-apps/package/inno/_code.iss"
LINUX_M4 = "desktop-apps/package/common/linux/defines.m4"
START = "desktop-apps/common/loginpage/src/panelrecent.js"
START_FR = "desktop-apps/common/loginpage/locale/fr.js"

# (fichier, texte d'origine, remplacement)
RULES = [
    # --- Application : nom, dossiers de données, registre, instance unique
    (DEFINES, '#define APP_TITLE "Euro-Office"', f'#define APP_TITLE "{SUITE}"'),
    (DEFINES, '# define APP_DATA_PATH "/euro-office/desktopeditors"', '# define APP_DATA_PATH "/kalyptik/office"'),
    (DEFINES, '# define REG_GROUP_KEY "euro-office"', '# define REG_GROUP_KEY "kalyptik"'),
    (DEFINES, '# define APP_MUTEX_NAME "asc:editors"', '# define APP_MUTEX_NAME "kalyptik:office"'),
    (DEFINES, '#  define DESKTOP_FILE_NAME "euro-office-desktopeditors"', '#  define DESKTOP_FILE_NAME "kalyptik-office"'),
    (DEFINES, '# define APP_DATA_PATH "/Euro-Office/DesktopEditors"', '# define APP_DATA_PATH "/Kalyptik/DesktopEditors"'),
    (DEFINES, '# define APP_REG_NAME  "Euro-Office"', '# define APP_REG_NAME  "Kalyptik"'),
    (DEFINES, '# define REG_GROUP_KEY "Euro-Office"', '# define REG_GROUP_KEY "Kalyptik"'),
    (DEFINES, '# define REG_UNINST_KEY "Euro-Office Desktop Editors"', f'# define REG_UNINST_KEY "{SUITE}"'),
    (DEFINES, '# define APP_MUTEX_NAME "EuroOffice-DesktopEditors"', '# define APP_MUTEX_NAME "KALYPTIK_OFFICE"'),
    (DEFINES, '#define WINDOW_NAME "Euro-Office"', f'#define WINDOW_NAME "{SUITE}"'),
    (DEFINES, '#define APP_USER_MODEL_ID "EuroOffice.Documents.5"', '#define APP_USER_MODEL_ID "Kalyptik.Office.1"'),
    (DEFINES, '#define APP_SIMPLE_WINDOW_TITLE "Euro-Office Editor"', f'#define APP_SIMPLE_WINDOW_TITLE "{SUITE}"'),
    (DEFINES, '#define FILE_PREFIX "eurooffice_"', '#define FILE_PREFIX "kalyptik_"'),
    (DEFINES, '#define URL_SITE                "https://github.com/Euro-Office"',
              f'#define URL_SITE                "{SITE}"'),

    # --- Français par défaut (application et installeur ; la langue reste modifiable)
    (DEFINES, '#define APP_DEFAULT_LOCALE "en-US"', '#define APP_DEFAULT_LOCALE "fr-FR"'),
    (INNO_COMMON, "[Languages]\n#ifdef _EuroOffice",
                  "[Languages]\nName: fr; MessagesFile: compiler:Languages\\French.isl;\n#ifdef _EuroOffice"),
    (INNO_COMMON, "Name: de; MessagesFile: compiler:Languages\\German.isl;\nName: fr; MessagesFile: compiler:Languages\\French.isl;\n",
                  "Name: de; MessagesFile: compiler:Languages\\German.isl;\n"),
    # Fichiers verrouillés (erreur 32) : Inno repère aussi qui bloque les dictionnaires…
    (INNO_COMMON, "SetupMutex                =EuroOffice-DesktopEditors-Setup",
                  "SetupMutex                =Kalyptik-Office-Setup\n"
                  "CloseApplicationsFilter   =*.exe,*.dll,*.chm,*.dic,*.aff"),
    # … et ferme, après confirmation, les processus encore lancés depuis le dossier
    # de l'application (editors.exe, editors_helper.exe…), avant de copier les fichiers.
    (INNO_CODE, "function PrepareToInstall(var NeedsRestart: Boolean): String;",
     "function KalyptikCloseRunning(): String;\n"
     "var\n"
     "  Locator, Service, Procs, Proc: Variant;\n"
     "  AppDir, ExePath: String;\n"
     "  I, N, Found: Integer;\n"
     "begin\n"
     "  Result := '';\n"
     "  AppDir := Lowercase(AddBackslash(ExpandConstant('{app}')));\n"
     "  try\n"
     "    Locator := CreateOleObject('WbemScripting.SWbemLocator');\n"
     "    Service := Locator.ConnectServer('.', 'root\\CIMV2');\n"
     "    Procs := Service.ExecQuery('SELECT ProcessId, ExecutablePath FROM Win32_Process WHERE ExecutablePath IS NOT NULL');\n"
     "    N := Procs.Count;\n"
     "    Found := 0;\n"
     "    for I := 0 to N - 1 do begin\n"
     "      Proc := Procs.ItemIndex(I);\n"
     "      ExePath := Proc.ExecutablePath;\n"
     "      ExePath := Lowercase(ExePath);\n"
     "      if Pos(AppDir, ExePath) = 1 then Found := Found + 1;\n"
     "    end;\n"
     "    if Found = 0 then exit;\n"
     "    if not WizardSilent() then\n"
     "      if IDOK <> MsgBox(ExpandConstant('{cm:UpdateAppRunning,{#sAppName}}'), mbInformation, MB_OKCANCEL) then begin\n"
     "        Result := FmtMessage(SetupMessage(msgSetupAppRunningError), ['{#sAppName}']);\n"
     "        exit;\n"
     "      end;\n"
     "    for I := 0 to N - 1 do begin\n"
     "      Proc := Procs.ItemIndex(I);\n"
     "      ExePath := Proc.ExecutablePath;\n"
     "      ExePath := Lowercase(ExePath);\n"
     "      if Pos(AppDir, ExePath) = 1 then\n"
     "        try\n"
     "          Proc.Terminate();\n"
     "        except\n"
     "          Log('Kalyptik : impossible de fermer ' + ExePath);\n"
     "        end;\n"
     "    end;\n"
     "    Sleep(1500);\n"
     "  except\n"
     "    Log('Kalyptik : liste des processus indisponible');\n"
     "  end;\n"
     "end;\n"
     "\n"
     "function PrepareToInstall(var NeedsRestart: Boolean): String;"),
    (INNO_CODE, "  path := ExpandConstant('{app}\\editors\\web-apps');\n  if DirExists(path) then DelTree(path, true, true, true);",
     "  Result := KalyptikCloseRunning();\n  if Result <> '' then exit;\n\n"
     "  path := ExpandConstant('{app}\\editors\\web-apps');\n  if DirExists(path) then DelTree(path, true, true, true);"),

    (INNO_COMMON, "Compression=lzma2/ultra64\nLZMAUseSeparateProcess=yes",
                  "Compression=lzma2/ultra64\nLanguageDetectionMethod=none\nLZMAUseSeparateProcess=yes"),

    (START_FR, "newPptx: 'Presentation',", "newPptx: 'Présentation',"),
    (START_FR, "actClouds: 'Clouds',", "actClouds: 'Stockage en ligne',"),
    (START_FR, "welWelcome: 'Bienvenue sur __COMPANY_NAME__ Desktop Editors !',", f"welWelcome: 'Bienvenue dans {SUITE} !',"),
    (START_FR, "ownCloud, Nextcloud and more.',", "ownCloud, Nextcloud et bien d\\'autres.',"),

    # --- Notification de nouvelle version (kalyptik/update/kalyptik-update.js)
    ("desktop-apps/common/loginpage/build/startpage.json",
     ',"../src/dialogabout.js"\n                    ,"../src/dialogproviders.js"',
     ',"../src/dialogabout.js"\n                    ,"../src/kalyptik-update.js"\n                    ,"../src/dialogproviders.js"'),

    # --- Numéro de version complet dans l'installeur (9.3.1.<numéro de build>)
    ("build/windows/build.ps1", '$VersionFull = "$ProductVersion.0"',
     '$VersionFull = "$ProductVersion.$(if ($BuildNumber -match \'^\\d+$\') { $BuildNumber } else { 0 })"'),

    # --- Polices manquantes à l'ouverture d'un document (kalyptik/fonts/kalyptik-fonts.js)
    ("web-apps/apps/documenteditor/main/index.html.deploy",
     '<script src="@@SRC_ROOT@@/apps/common/main/lib/util/docserviceworker.js?__inline=true"></script>',
     '<script src="@@SRC_ROOT@@/apps/common/main/lib/util/docserviceworker.js?__inline=true"></script>\n'
     '    <script src="@@SRC_ROOT@@/apps/common/main/lib/util/kalyptik-fonts.js?__inline=true"></script>'),

    # --- Modules Kalyptik (extensions préparées par apply-kalyptik.sh, étape 9)
    ("build/.docker/desktop-composer.bake.Dockerfile",
     "    WORKDIR /editors/sdkjs-plugins",
     "    COPY build/kalyptik-plugins/ /editors/sdkjs-plugins/\n"
     "    WORKDIR /editors/sdkjs-plugins"),

    # --- Propriétés de l'exécutable Windows
    (VERSION, '#define VER_FILEDESCRIPTION_STR     "Euro-Office Desktop Editors\\0"',
              f'#define VER_FILEDESCRIPTION_STR     "{SUITE}\\0"'),
    (VERSION, '#define VER_PRODUCTNAME_STR         "Euro-Office\\0"', f'#define VER_PRODUCTNAME_STR         "{SUITE}\\0"'),

    # --- Fenêtre « À propos » (Linux : ABOUT_PAGE_APP_NAME vient de COMPANY_NAME/PRODUCT_NAME)
    ("build/windows/build.ps1", '$env:ABOUT_PAGE_APP_NAME  = "$ProductName"', '$env:ABOUT_PAGE_APP_NAME  = "$CompanyName $ProductName"'),
    ("desktop-apps/win-linux/src/prop/cmainwindowimpl.cpp",
     '_json_obj["appname"]    = "Euro-Office Desktop Editors";', f'_json_obj["appname"]    = "{SUITE}";'),

    # --- Installeur Windows (doit rester cohérent avec defines.h ci-dessus)
    (INNO, '; -- Euro-Office Desktop Editors Defines --', f'; -- {SUITE} Defines --'),
    (INNO, '#define sCompanyName                    "Euro-Office"', '#define sCompanyName                    "Kalyptik"'),
    (INNO, '#define sProductName                    "Desktop Editors"', '#define sProductName                    "Office"'),
    (INNO, '#define sAppName                        str(sCompanyName)', f'#define sAppName                        "{SUITE}"'),
    (INNO, '#define sAppPublisher                   "Euro-Office"', '#define sAppPublisher                   "Kalyptik"'),
    (INNO, '#define sAppPublisherURL                "https://github.com/Euro-Office/DesktopEditors"', f'#define sAppPublisherURL                "{SITE}"'),
    (INNO, '#define sAppSupportURL                  "https://github.com/Euro-Office/DesktopEditors/issues"', f'#define sAppSupportURL                  "{SITE}"'),
    (INNO, '#define sAppIconName                    "Euro-Office"', f'#define sAppIconName                    "{SUITE}"'),
    (INNO, '#define APP_USER_MODEL_ID               "EuroOffice.Documents.5"', '#define APP_USER_MODEL_ID               "Kalyptik.Office.1"'),
    # Types de fichiers Windows (ProgID) propres à Kalyptik : pas de conflit avec Euro-Office installé à côté
    (INNO, '#define ASCC_REG_PREFIX                 "EuroOffice"', '#define ASCC_REG_PREFIX                 "Kalyptik"'),
    (INNO, '#define ASSOC_PROG_ID                   "EuroOffice.Editors"', '#define ASSOC_PROG_ID                   "Kalyptik.Editors"'),
    # Lanceur DesktopEditors.exe (listes de raccourcis) : même identifiant que l'application
    ("desktop-apps/win-linux/CMakeLists.txt", '        APP_USER_MODEL_ID="EuroOffice.Documents.5"', '        APP_USER_MODEL_ID="Kalyptik.Office.1"'),
    (INNO, '#define APP_MUTEX_NAME                  "EuroOffice-DesktopEditors"', '#define APP_MUTEX_NAME                  "KALYPTIK_OFFICE"'),
    (INNO, '#define ASSC_APP_NAME                   "Euro-Office"', f'#define ASSC_APP_NAME                   "{SUITE}"'),
    (INNO, '#define ASCC_REG_REGISTERED_APP_NAME    "Euro-Office Editors"', f'#define ASCC_REG_REGISTERED_APP_NAME    "{SUITE}"'),
    (INNO, '#define ASSOC_APP_FRIENDLY_NAME         "Euro-Office Editors"', f'#define ASSOC_APP_FRIENDLY_NAME         "{SUITE}"'),

    # --- Linux : nom affiché dans le menu des applications
    (LINUX_M4, "define(`_NAME',M4_COMPANY_NAME)dnl", f"define(`_NAME',{SUITE})dnl"),
    (LINUX_M4, "define(`_GENERICNAME',Document Editor)dnl", "define(`_GENERICNAME',Office Suite)dnl"),

    # --- Écran d'accueil : cartes « Créer » aux noms et couleurs des logiciels
    (START, "title: utils.Lang.newDoc,\n                            langKey: 'newDoc',",
            "title: 'KalyptWrite',\n                            langKey: 'kalyptWrite',"),
    (START, "gradientColorStart: '#4298C5',\n                                gradientColorEnd: '#2D84B2',\n                                bgColorWinXP: '#287ca9',",
            "gradientColorStart: '#2563EB',\n                                gradientColorEnd: '#1D4ED8',\n                                bgColorWinXP: '#2563EB',"),
    (START, "title: utils.Lang.newXlsx,\n                            langKey: 'newXlsx',",
            "title: 'KalyptCalc',\n                            langKey: 'kalyptCalc',"),
    (START, "gradientColorStart: '#5BB514',\n                                gradientColorEnd: '#318C2B',\n                                bgColorWinXP: '#3aa133',",
            "gradientColorStart: '#059669',\n                                gradientColorEnd: '#047857',\n                                bgColorWinXP: '#059669',"),
    (START, "title: utils.Lang.newPptx,\n                            langKey: 'newPptx',",
            "title: 'KalyptPoint',\n                            langKey: 'kalyptPoint',"),
    (START, "gradientColorStart: '#F4893A',\n                                gradientColorEnd: '#DE7341',\n                                bgColorWinXP: '#f36700',",
            "gradientColorStart: '#D97706',\n                                gradientColorEnd: '#B45309',\n                                bgColorWinXP: '#D97706',"),
    (START, "title: utils.Lang.newForm,\n                            langKey: 'newForm',",
            "title: 'KalyptForm',\n                            langKey: 'kalyptForm',"),
    (START, "gradientColorStart: '#F36653',\n                                gradientColorEnd: '#D2402D',\n                                bgColorWinXP: '#e54d39',",
            "gradientColorStart: '#7C3AED',\n                                gradientColorEnd: '#6D28D9',\n                                bgColorWinXP: '#7C3AED',"),
]

# Libellé des modèles de formulaire (.docxf) dans l'installeur Windows, toutes langues
# --- Application macOS : lien « Licence » de la fenêtre « À propos » (sources AGPL)
RULES.append(("desktop-apps/macos/Euro-Office/Code/Controllers/About/ASCAboutController.m",
              '[NSURL URLWithString:@"https://github.com/Euro-Office/DesktopEditors/blob/main/LICENSE"]',
              '[NSURL URLWithString:@"https://github.com/HadesSama63/kalyptik-office/blob/HEAD/LICENSE"]'))

BULK = [("desktop-apps/package/inno/_messages.iss", "Euro-Office", "KalyptForm")]


# --- Application macOS : nom dans les menus (« À propos de… », « Masquer… »,
# « Terminer… ») et dans les messages traduits. Dans Localizable.strings, la clé
# (texte anglais cherché par le code) ne change pas : seule la traduction change.
MAC_DIR = "desktop-apps/macos/Euro-Office"
MAC_NAMES = ("ONLYOFFICE", "Euro-Office")
STRINGS_LINE = re.compile(r'^(\s*"(?:[^"\\]|\\.)*"\s*=\s*")((?:[^"\\]|\\.)*)("\s*;)', re.M)


def read_any(path):
    data = path.read_bytes()
    enc = "utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8"
    return data.decode(enc), enc


def rename(text):
    for name in MAC_NAMES:
        text = text.replace(name, SUITE)
    return text


def brand_macos(check):
    base = ROOT / MAC_DIR
    if not base.is_dir():
        return 0
    changed = 0
    files = sorted(base.glob("*.lproj/Main.strings")) + sorted(base.glob("*.lproj/Localizable.strings")) \
        + [base / "Base.lproj/Main.storyboard"]
    for path in files:
        if not path.is_file():
            continue
        text, enc = read_any(path)
        if path.name == "Localizable.strings":
            new = STRINGS_LINE.sub(lambda m: m.group(1) + rename(m.group(2)) + m.group(3), text)
        else:
            new = rename(text)
        if new != text:
            changed += 1
            if not check:
                path.write_bytes(new.encode(enc))
    return changed


def read(rel):
    return (ROOT / rel).read_bytes().decode("utf-8")  # garde BOM et fins de ligne telles quelles


def write(rel, text):
    (ROOT / rel).write_bytes(text.encode("utf-8"))


def main():
    check = "--check" in sys.argv
    errors, applied = [], 0
    for rel, old, new in RULES:
        text = read(rel)
        if "\r\n" in text:  # fichier en fins de ligne Windows
            old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
        if old in new and new in text:  # règle qui ajoute du texte, déjà appliquée
            continue
        if old in text:
            if text.count(old) != 1:
                errors.append(f"{rel}: « {old.splitlines()[0]} » trouvé {text.count(old)} fois (1 attendu)")
                continue
            applied += 1
            if not check:
                write(rel, text.replace(old, new))
        elif new not in text:
            errors.append(f"{rel}: règle introuvable, Euro-Office a changé cette ligne : « {old.splitlines()[0]} »")
    for rel, old, new in BULK:
        text = read(rel)
        if old in text:
            applied += 1
            if not check:
                write(rel, text.replace(old, new))
    mac = brand_macos(check)
    if mac:
        print(f"macOS : nom Kalyptik Office dans {mac} fichier(s) de textes")
    for e in errors:
        print("ERREUR", e, file=sys.stderr)
    print(f"{applied} règle(s) {'applicable(s)' if check else 'appliquée(s)'}, {len(errors)} erreur(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
