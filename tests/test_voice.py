from camgeom.voice import match_command


def test_matches_the_primary_pause_word() -> None:
    assert match_command("congela") == "pausar"


def test_matches_pause_synonyms() -> None:
    for word in ("congelar", "pausa"):
        assert match_command(word) == "pausar"


def test_matches_the_primary_resume_word() -> None:
    assert match_command("continua") == "continuar"


def test_matches_resume_synonyms() -> None:
    for word in ("continuar", "retoma", "retomar"):
        assert match_command(word) == "continuar"


def test_does_not_match_common_words_prone_to_false_positives() -> None:
    # "para"/"parar" são palavras comuns demais no dia a dia para disparar um
    # comando sempre que o microfone as ouvir numa conversa qualquer.
    assert match_command("para") is None
    assert match_command("isso é para você") is None


def test_finds_the_command_word_inside_a_longer_utterance() -> None:
    assert match_command("quero congelar agora por favor") == "pausar"
    assert match_command("pode continuar por favor") == "continuar"


def test_is_case_insensitive() -> None:
    assert match_command("CONGELA") == "pausar"


def test_returns_none_for_unrelated_or_empty_text() -> None:
    assert match_command("") is None
    assert match_command("ola tudo bem com voce") is None


def test_first_recognized_command_word_wins() -> None:
    # texto ambíguo (não deve acontecer na prática, mas o comportamento é determinístico)
    assert match_command("continua e depois congela") == "continuar"
