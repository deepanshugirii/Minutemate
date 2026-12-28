from app.parsing.clean import Turn, label


def opted_in(turns: list[Turn], names: list[str]) -> list[Turn]:
    allowed = {label(n) for n in names}
    return [t for t in turns if t.speaker in allowed]
