#!/bin/sh
# Re-render the diagrams. Requires Graphviz (dot) and matplotlib.
# The two .puml files hold the same component and sequence views for PlantUML users.
cd "$(dirname "$0")"
for f in coordinator_workflow coverage_workflow data_model; do
  dot -Tpng -Gdpi=170 "$f.dot" -o "rendered/$f.png"
done
python sequence.py
python layered.py
