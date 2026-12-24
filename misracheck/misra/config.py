"""Analysis configuration (command line, GUI and misracheck.json)."""

import json


class Config(object):
    DEFAULTS = {
        "rules": "",                    # empty: all guidelines
        "exclude_rules": "",
        "platform": "ilp32",
        "include_dirs": [],
        "defines": {},
        "exclude": [],                  # files that are not analysed (glob)
        "bool_types": ["bool_t", "boolean", "boolean_t", "BOOL"],
        "bool_macros": ["true", "false", "TRUE", "FALSE"],
        "bitfield_types": [],           # extra typedefs allowed by Rule 6.1
        "trace_pattern": "",            # Dir 3.1, e.g. "REQ-[0-9]+"
        "lang": "tr",
    }

    def __init__(self, **kw):
        for k, v in self.DEFAULTS.items():
            setattr(self, k, type(v)(v))
        self.update(kw)

    def update(self, d):
        for k, v in d.items():
            if k not in self.DEFAULTS:
                raise ValueError("unknown option '%s'" % k)
            want = type(self.DEFAULTS[k])
            if k in ("rules", "exclude_rules") and isinstance(v, list):
                v = ",".join(v)
            if k == "defines" and isinstance(v, list):
                v = dict((x.split("=", 1) + ["1"])[:2] for x in v)
            if not isinstance(v, want):
                raise ValueError("option '%s' must be of type %s" % (k, want.__name__))
            setattr(self, k, v)

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("configuration must be a JSON object")
        return cls(**data)
