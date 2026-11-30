"""Launch the copied-save manual preview of the real native companion.

Click Connect in the separate controller window, then hold a mouse direction button. Keyboard control is
optional. The short mode has two eight-second attempts; --sustained uses a renewable session of up to five world minutes. Two-PC play is pending.
"""
import sys
import coop_diagnose

if __name__=='__main__':
    if '--prompt-seed' in sys.argv:
        sys.argv.remove('--prompt-seed')
        try: seed=input('Offline profile path: ').strip().strip('"')
        except (EOFError,KeyboardInterrupt): raise SystemExit(2)
        if not seed: raise SystemExit('An offline profile is required.')
        sys.argv.extend(['--seed-profile',seed])
    print('Loading a copied save. A separate Co-op controller window opens after the save has loaded.',flush=True)
    print('Click Connect there, wait for Ready, then HOLD a direction button with the mouse. Release to stop.',flush=True)
    print('One session up to five world minutes.' if '--sustained' in sys.argv else 'Two bounded eight-second attempts.',flush=True)
    sys.argv.extend(['--native-manual-peer'])
    coop_diagnose.main()
