"""Launch the copied-save, two-attempt keyboard preview of the real native companion.

Press Enter in the controller window, then use WASD/arrows and Space. Each attempt retains the existing
eight-world-second motion cap. This is delivery 2's manual preview, not sustained or two-PC gameplay.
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
    print('Loading a copied save. Press Enter in the controller window when ready, then use WASD/arrows.',flush=True)
    print('One session up to five world minutes.' if '--sustained' in sys.argv else 'Two bounded eight-second attempts.',flush=True)
    sys.argv.extend(['--native-manual-peer'])
    coop_diagnose.main()
