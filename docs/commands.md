# Forms for commands

`ictdesignappkit.commands.forms` describes the commands of `ictutils`, the command line of
[`ictdesign`](https://www.ictdesign.dev/), as web forms: each command's title, its questions, and
which of them are files. An app shows the form, keeps the files people give, and runs the command
with the arguments the answers make. It holds no views and runs nothing.

```python
from ictdesignappkit.commands.forms import arguments, form

grid = form("grid")
print(grid.title)
print([(f.label, f.kind) for f in grid.fields])
print(arguments("grid", {"kind": "cwdm"}))
```

```text
List WDM channels
[('Kind', 'choice'), ('Spacing', 'number'), ('Band', 'text')]
['grid', 'cwdm']
```

`all_forms()` has every command in `OFFERED` that the installed `ictdesign` has. The questions come
from the command's own parser, so a new option appears by itself.

## Running one

`arguments()` raises `FormError`, whose text is for the person, when an answer can't be used.
Otherwise it returns the arguments for `python -m ictdesign`. Run them in a folder of their own:

- Put the files given for a field in a folder named after it: `file/set.pdf` for `file`.
- Pass their paths by field as `uploads`.
- Make a folder `results`. A command writes only there.
- A field with `in_project` set is a file that reads others beside it, such as a hall's file and its
  rules. Give it from a folder that has them all, or put them in the field's folder too.
- `OFFERED[command].processes` names the option for how many processes to run, if there is one. On
  a shared server, set that yourself instead of asking.

A person can't add an option, or name a path on the server, through an answer. A file they give
can still name other files, as a hall file does. So on a server, run the command where it can read
only its own folder.
