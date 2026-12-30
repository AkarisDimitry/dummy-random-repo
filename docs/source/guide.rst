User guide
==========

Installation
------------

Install with Python 3.10 or newer::

   pip install git+https://github.com/AkarisDimitry/dummy-random-repo.git

The packaged archive needs no Git checkout at runtime. Use the command-line interface::

   dummy-history verify
   dummy-history summary --source dummy-random-repo2
   dummy-history rows dummy-random-repo data.json --limit 5
   dummy-history manifest

Python quickstart
-----------------

.. code-block:: python

   from dummy_history import load_history, summarize_history, read_snapshot

   records = load_history("dummy-random-repo2")
   print(summarize_history(records))
   raw = read_snapshot("dummy-random-repo2", "data.json")

Source archives
---------------

The unified repository retains both original histories and their exact source-tip files. The first source contains 447 commits and four files at commit ``807f563``; the second contains 3,229 commits and two files at ``245aead``. All six snapshots total 17,513 bytes and are checked using SHA-256.

Each original Git record includes the author and committer timestamps, commit ID, parent IDs, graph-order index, classification, and additions, deletions and changed-file counts. The original repositories were synthetic history generation experiments; the dates are preserved as historical test data.

The first source's ``data.json`` is a legacy text file containing 100 dummy rows. Use :func:`dummy_history.load_dummy_rows` to read normalized rows while retaining original line numbers and repeated commit indices. The original file bytes remain available with :func:`dummy_history.read_snapshot`.

For generating additional synthetic repositories, use the `companion fixture generator <https://akarisdimitry.github.io/random-repo/>`__.
