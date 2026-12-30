Examples and gallery
====================

Original history in motion
--------------------------

.. image:: ../../examples/results/archive_history.gif
   :alt: Both original source histories progressively revealed in graph order
   :width: 100%

The animation reveals actual commit records from each original source, including their author-date distributions, author and committer relationships, and accumulated Git line changes. The archived synthetic histories are preserved for chronological and graph traversal tests.

.. image:: ../../examples/results/archive_dashboard.png
   :alt: Actual source commit counts, date offsets, file changes and normalized original text rows
   :width: 100%

The complete visualizations use the packaged archive. The static figure includes the counts for the 458 normalized legacy text rows and all 3,676 source commits. Download the :download:`machine-readable summary <../../examples/results/archive_summary.json>`.

Reproduce from a checkout::

   pip install -e ".[examples]"
   python examples/generate_gallery.py
