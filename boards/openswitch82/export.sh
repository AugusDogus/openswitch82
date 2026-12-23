#!/bin/sh
# Regenerates mfg/openswitch82/ from the saved design. Stops on any ERC or DRC error.
set -eu
cd "$(dirname "$0")"
K=${KICAD_CLI:-kicad-cli}
B=openswitch82
OUT=../../mfg/$B
rm -rf "$OUT"; mkdir -p "$OUT/gerbers"

$K sch erc --severity-error --exit-code-violations -o "$OUT/erc.rpt" $B.kicad_sch
$K pcb drc --severity-error --schematic-parity --exit-code-violations -o "$OUT/drc.rpt" $B.kicad_pcb

$K pcb export gerbers --subtract-soldermask --precision 6 -o "$OUT/gerbers" \
  -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts $B.kicad_pcb
$K pcb export drill --format excellon --excellon-units mm --excellon-separate-th --generate-map --map-format gerberx2 -o "$OUT/gerbers/" $B.kicad_pcb
# The board file still holds KiCad's default stackup; the ordered one is in openswitch82.fab.json, so leave the job file out.
rm -f "$OUT"/gerbers/*.gbrjob
(cd "$OUT/gerbers" && zip -q "../$B-gerbers.zip" ./*)

$K sch export bom --fields 'Reference,Value,Footprint,MPN,LCSC,${QUANTITY}' --labels 'Designator,Comment,Footprint,MPN,LCSC,Qty' \
  --group-by Value,Footprint,MPN,LCSC --ref-range-delimiter '' --exclude-dnp -o "$OUT/bom-all.csv" $B.kicad_sch
$K pcb export pos --format csv --units mm --side both --exclude-dnp -o "$OUT/positions-kicad.csv" $B.kicad_pcb
# Assembly files hold only what the fab stocks; the rest (RCA jacks, SELECT button) is soldered by hand.
python3 - "$OUT" <<'PY'
import csv, sys
out = sys.argv[1]
bom = list(csv.DictReader(open(f"{out}/bom-all.csv")))
fab = [r for r in bom if r["LCSC"]]
refs = {x for r in fab for x in r["Designator"].split(",")}
with open(f"{out}/bom-assembly.csv", "w", newline="") as f:
    w = csv.DictWriter(f, bom[0].keys()); w.writeheader(); w.writerows(fab)
pos = [r for r in csv.DictReader(open(f"{out}/positions-kicad.csv")) if r["Ref"] in refs]
with open(f"{out}/positions-assembly.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    w.writerows([r["Ref"], r["PosX"], r["PosY"], "T" if r["Side"] == "top" else "B", r["Rot"]] for r in pos)
missing = refs - {r["Ref"] for r in pos}
if missing: sys.exit(f"parts without a placement: {sorted(missing)}")
print(f"{len(refs)} assembled parts, {sum(int(r['Qty']) for r in bom) - len(refs)} soldered by hand")
PY
$K sch export pdf -o "$OUT/schematic.pdf" $B.kicad_sch
$K pcb export step --force --subst-models --no-dnp -o "$OUT/$B.step" $B.kicad_pcb
