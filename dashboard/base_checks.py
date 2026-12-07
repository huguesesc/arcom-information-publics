"""Assert rendered notes against independently counted survey/filter bases."""
import re


def check_base_notes(app, expected):
    notes = [c.value for c in app.caption if c.value.startswith('Échantillon total de l’enquête')]
    assert len(notes) == len(expected), (len(notes), len(expected))
    rule = 'n < 50 : pourcentage masqué (règle du projet, pas une règle ARCOM)'
    for note, spec in zip(notes, expected):
        total, filtered, valid, weight, conditional, missing = spec
        assert f': N={total} · Public filtré : N={filtered} · Base valide de la question : ' in note, note
        first, second = note.split('\n')
        displayed = first.split('Base valide de la question : ')[1].strip()
        if isinstance(valid, dict):
            wanted = ' ; '.join(f'{label} : n={int(n)}' for label, n in valid.items())
            small = any(n < 50 for n in valid.values())
        else:
            wanted = f'n={int(valid)}'
            small = valid < 50
        if missing is not None:
            wanted += f' · Non-réponses / hors base : {missing}'
        assert displayed == wanted, (displayed, wanted)
        assert f'Base conditionnelle : {conditional} · Taux pondérés ({weight}) · {rule}' in second, second
        assert ('Lignes masquées :' in second) == small, second
        if isinstance(valid, dict):
            for label, n in valid.items():
                assert (f'{label} (n={int(n)})' in second) == (n < 50), second

        elif small:
            masked_counts = re.findall(r'\(n=(\d+)\)', second)
            assert masked_counts and all(int(n) == valid for n in masked_counts), second
