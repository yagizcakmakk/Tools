# llrgen: Pseudocode and LLR generator for C/C++

> This repository also contains [`misracheck`](misracheck/README.md): MISRA C:2012 checks and unit test generation for C99 projects, with a GUI (documentation in Turkish).

`llrgen` scans a C/C++ project and produces the following for **every function**:

- **pseudocode**,
- one **interface LLR** (parameters, their direction and the return type),
- **functional LLRs**: one requirement per condition, loop and `switch` branch.

It handles `if`/`else`, early `return`, `switch`/`case` (including fall-through), loops, `break`/`continue`, `goto` and `try`/`catch`. Conditions are combined along each path. For example, code that follows a guard such as `if (id >= 4U) return -1;` automatically gets the condition `when id < 4U`.

The tool uses only the **Python 3 standard library**. It needs no internet access and no extra packages, so it runs on air-gapped machines.

## Usage

```
python llrgen.py PROJECT_DIR -o OUTPUT_DIR
```

Running `python llrgen.py` with no arguments opens a small **GUI** with folder pickers.

| Option | Description |
|---|---|
| `--lang en\|tr` | Language of requirements and pseudocode (default `en`) |
| `--prefix LLR` | ID prefix. IDs look like `LLR-<FILE>-<FUNCTION>-001` |
| `--granularity block\|statement` | `block`: consecutive actions under the same condition form one LLR. `statement`: one LLR per action |
| `--no-interface` | Skip the interface LLRs |
| `--exclude PATTERN` | Exclude folders or files, e.g. `--exclude test* --exclude third_party` |
| `--formats html,csv,md,txt` | Choose which outputs to write |
| `--csv-delimiter ";"` | CSV delimiter (default `,`, or `;` with `--lang tr`) |

## Outputs

| File | Contents |
|---|---|
| `llr_report.html` | Searchable report: signature, description, pseudocode and LLR table |
| `llr.csv` | ID, file, function, lines, type, requirement. Ready for Excel or DOORS import |
| `llr.md` | Can be added to Doxygen as a page (see below) |
| `pseudocode.txt` | All pseudocode and LLRs as plain text |

Function descriptions are taken from Doxygen comments (`@brief`, `@param[in]`, `@return`). When the comment sits only on the prototype in a `.h` file, it is still found.

A sample input is in [`examples/sample_project`](examples/sample_project) and its generated output is in [`examples/sample_output`](examples/sample_output).

Example output line:

> When `id < 4U` and `speed > MAX_SPEED`, the `motor_set_speed` function shall set `speed` to `MAX_SPEED`.

## Adding the LLRs to a Doxygen PDF

Add `llr.md` to the `INPUT` list in your Doxyfile:

```
INPUT = src inc llr_out/llr.md
```

Run Doxygen, then build the PDF with `latex/make.bat` (or `make`). The LLRs appear as a separate page.

## Standalone .exe for machines without Python

On a machine with internet access, run:

```
pip install pyinstaller
pyinstaller --onefile llrgen.py
```

Copy `dist/llrgen.exe` to the target machine. It does not need Python installed.

## Limitations

- The requirements are **reverse-engineered from the code**. They describe what the code *does*, not what it was *supposed* to do. In a DO-178C-style process, treat the output as a draft that engineering must review.
- For preprocessor conditionals (`#if`/`#ifdef`), only the first branch is processed. For `#if 0` blocks, the `#else` branch is used instead. Macros are not expanded.
- Macro calls without a trailing semicolon and very complex C++ template code may be misread.
