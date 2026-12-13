"""Copy IMPACT World+ 2.1 regionalized from an older project into plca_metals.

The IW+ 2.1 regionalized package (regioinvent, for ecoinvent 3.10) points to the codes of
an older 'biosphere3_spatialized_flows'. regioinvent 1.4 recreated that database with new
codes, so the CFs are re-linked here by flow (name, categories).

Creates the method families with " (plca_metals)" appended to their names; existing methods
are not changed. Run once:  python import_iw21_regionalized.py
"""
import bw2data as bd

SOURCE_PROJECT = "metallican"
TARGET_PROJECT = "plca_metals"
FAMILIES = [
    "IMPACT World+ Damage 2.1_regionalized for ecoinvent v3.10",
    "IMPACT World+ Midpoint 2.1_regionalized for ecoinvent v3.10",
]
SUFFIX = " (plca_metals)"
BIOSPHERES = ["biosphere3", "biosphere3_spatialized_flows"]

# Flows renamed between the ecoinvent 3.10 and 3.12 biospheres
RENAMED = {
    "Chloromethane": "Methylchloride",
    "Methane, bromo-, Halon 1001": "Bromomethane",
    "Methane, bromochlorodifluoro-, Halon 1211": "Bromochlorodifluoromethane",
    "Methane, bromotrifluoro-, Halon 1301": "Bromotrifluoromethane",
}


def flow_names(renamed=None):
    """(database, code) -> (name, categories) for the biosphere databases."""
    renamed = renamed or {}
    return {
        f.key: (renamed.get(f["name"], f["name"]), tuple(f.get("categories", ())))
        for db in BIOSPHERES
        for f in bd.Database(db)
    }


bd.projects.set_current(SOURCE_PROJECT)
old_flows = flow_names(RENAMED)
methods = {}
for m in bd.methods:
    if m[0] in FAMILIES:
        methods[m] = (bd.Method(m).load(), bd.methods[m])

bd.projects.set_current(TARGET_PROJECT)
new_keys = {v: k for k, v in flow_names().items()}

for m, (cfs, meta) in sorted(methods.items()):
    data, lost = [], 0
    for cf in cfs:
        key = new_keys.get(old_flows.get(tuple(cf[0])))
        if key is None:
            lost += 1
        else:
            data.append((key, *cf[1:]))
    new_name = (m[0] + SUFFIX, *m[1:])
    method = bd.Method(new_name)
    if method.registered:
        method.deregister()
    method.register(**{k: v for k, v in meta.items() if k not in ("abbreviation", "num_cfs")})
    method.write(data)
    print(f"{m[2]:<60} {len(data):>7} CFs, {lost} without match")
