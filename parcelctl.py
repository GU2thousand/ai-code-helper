#!/usr/bin/env python3
"""Small interactive console for warehouse dispatch."""

PACKING = ('P-02', 'P-10')
READY = ('P-01', 'P-03')


def main():
    print('Dispatch console')
    while True:
        try:
            parts = input('dispatch> ').split()
        except EOFError:
            return
        if not parts:
            continue
        if parts == ['quit']:
            print('bye')
            return
        if parts == ['list']:
            print(' '.join(sorted(PACKING + READY)))
        else:
            print('ERR unknown command')


if __name__ == '__main__':
    main()
