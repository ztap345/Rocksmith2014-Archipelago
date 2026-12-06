# Bundled catalog scanner dependencies

These are unmodified upstream Windows x64 CPython 3.13 wheels, shipped as resources
for offline use. They are not installed into Archipelago or imported by generation.
The client validates/extracts them into its private Archipelago cache and uses them
only in a separate scanner process. No runtime downloads or pip calls occur.

| Distribution | Pinned version | Upstream license |
| --- | --- | --- |
| rsrtools | 1.1.0 | MIT |
| pycryptodome | 3.23.0 | BSD-2-Clause / public domain |
| pydantic | 2.12.5 | MIT |
| pydantic-core | 2.41.5 | MIT |
| simplejson | 3.20.2 | MIT / Academic Free License (see wheel notice) |
| tomli-w | 1.2.0 | MIT |
| typing-extensions | 4.15.0 | Python Software Foundation license |
| annotated-types | 0.7.0 | MIT |
| typing-inspection | 0.4.2 | MIT |

Each wheel retains its original `.dist-info` metadata and license notices; those
notices are also retained when extracted. Refer to the complete upstream notices
inside each wheel for applicable terms. No upstream source has been modified.

`manifest.json` pins the SHA-256 of every wheel and every extracted file. The bundle
identity is the SHA-256 of that manifest. Dependencies came from PyPI versioned releases:
https://pypi.org/project/rsrtools/1.1.0/ (and each distribution's corresponding release).
The wheel files are source-controlled release inputs, not local build outputs.

To retrieve the same wheels for an audit, use the project's Python environment:

```bash
python -m pip download --only-binary=:all: --platform win_amd64 --python-version 313 \
  --implementation cp --abi cp313 --dest build/scanner-wheels \
  rsrtools==1.1.0 pycryptodome==3.23.0 pydantic==2.12.5 pydantic-core==2.41.5 \
  simplejson==3.20.2 tomli-w==1.2.0 typing-extensions==4.15.0 \
  annotated-types==0.7.0 typing-inspection==0.4.2
```

Compare downloaded hashes with the manifest before replacement. Dependency upgrades
require regenerating both hash lists and repeating frozen-runtime/offline/catalog
parity tests. Do not silently substitute wheels for another Python ABI/architecture.
Archipelago's preloaded typing-extensions is reused only at the exact pinned version;
other preloaded dependency conflicts fail with a clear scan error.

Welder exposes no public entry-length API. The adapter uses its pinned `_toc_entries`
to enforce the 16 MiB manifest limit before inflation. Only JSON manifests and optional
`toolkit.version` metadata are read; audio/chart/artwork entries are never requested.
