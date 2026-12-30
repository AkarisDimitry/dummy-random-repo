Development
===========

Reproduce the original archive
------------------------------

Use a full Git checkout containing both original source-tip commits. Their full object IDs and all snapshot hashes are recorded in ``src/dummy_history/data/manifest.json``.

.. code-block:: shell

   pip install -e ".[dev,docs,examples]"
   python tools/capture_archive.py
   python examples/generate_gallery.py
   ruff check src tools tests examples main.py
   ruff format --check src tools tests examples main.py
   pytest
   sphinx-build -W -b html docs/source docs/_build/html

The extraction reads the metadata and Git numstat output in a single traversal per source. It retains no identity or credential fields in the extracted commit table. Every original source-tip file is preserved byte for byte; historical scripts are text resources. The test suite compares all captured commit IDs, parent relationships, timestamps and snapshots with the original Git objects.

The build workflow checks source ancestry in the unified history. The documentation and runtime package use committed archive resources and can be built without downloading the former source repository.
