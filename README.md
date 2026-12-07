# Dispatch console

Run `python3 -B parcelctl.py` and wait for `dispatch> `. `list` prints parcel IDs in order. `quit` exits.

The public acceptance driver sends one real PTY action at a time and retains startup, application responses, and shutdown. `python3 -B check_terminal.py --mode baseline --out <file>` checks current behavior. `--mode feature` checks `status <id>` using the same terminal. It requires PACKING for P-02, READY for P-01, an explicit unknown-parcel error, wrong-arity recovery, and the same listing. Store probe logs in ignored `.proof/`.
