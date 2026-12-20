import os

# Tests run the runner scripts as subprocesses; they must not append rows to the real RUN_LOG.md.
os.environ["PINNED_NO_RUNLOG"] = "1"
