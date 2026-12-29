# ARU refresh corruption repair

This guarded script repairs five ARU postgraduate international-fee rows. It verifies each course identity, current January 2027 / £400 state, source metadata, deposit and scholarship values, and the earlier audit that records the correct fee before the £400 parser error. If any guard fails, it aborts without writes.

The repair restores the September 2027 intake and verified 2027/28 international tuition. It preserves the saved scholarship and deposit values and writes a new `TuitionUpdateAudit` entry. It is idempotent: running it after a successful repair reports that the records are already restored.

From the project root, run:

```bash
python manage.py shell -c "exec(open('scripts/universities/uk/aru/repair_refresh_corruption_20261224.py', encoding='utf-8').read())"
```

Review the preflight and applied output. Then verify the five rows in Django shell. No database changes are made while preparing this script.
