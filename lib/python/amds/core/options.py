"""The command line and the resources of AMDS as the Motif version reads
them (XtAppInitialize, class AMDS): the options of the X toolkit and of
AMDS (amxapp.c) become resource entries of the program; the resource
database is the resources compiled into the library, then the command
line (no resource files of an X installation)."""

from ...divgeo.core import options, resources

NOARG, SEPARG = options.NOARG, options.SEPARG

# The options of AMDS (amxapp.c, commandLineOptions)
AMDS_OPTIONS = (
    ("-help", "displayHelp", NOARG, "1"),
    ("/help", "displayHelp", NOARG, "1"),
    ("-h", "displayHelp", NOARG, "1"),
    ("/h", "displayHelp", NOARG, "1"),
    ("-?", "displayHelp", NOARG, "1"),
    ("/?", "displayHelp", NOARG, "1"),
    ("?", "displayHelp", NOARG, "1"),
    ("-nocfg", "loadConfig", NOARG, "0"),
    ("-cfg", "configFile", SEPARG, None),
    ("-nores", "checkResources", NOARG, "0"),
    ("-nohelp", "checkHelpFile", NOARG, "0"),
)

CLASS = "AMDS"


def parse(argv):
    """(remaining argv with argv[0], program name, command line database)."""
    return options.parse(argv, AMDS_OPTIONS)


def database(fallback, cmdline):
    """The resource database of the program: the resources compiled into
    the library (fallback), then the command line."""
    db = resources.Database()
    for line in fallback:
        db.put_line(line)
    db.merge(cmdline)
    return db
