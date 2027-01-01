"""Compare directory labels with geographic states without changing source fields."""
from point_index import withhold


def state_name(series):
    names = series.str.upper().str.replace("&", "AND", regex=False).str.replace("[^A-Z]", "", regex=True)
    return names.replace({
        "ORISSA": "ODISHA",
        "NCTOFDELHI": "DELHI",
        "DELHINCT": "DELHI",
        "JANDK": "JAMMUANDKASHMIR",
        "ANDAMANANDNICOBARISLANDS": "ANDAMANANDNICOBAR",
        "ANDAMANANDNICOBARISLAND": "ANDAMANANDNICOBAR",
        "DADRAANDNAGARHAVELIANDDAMANANDDIU": "DADRANAGARHAVELIDAMANANDDIU",
        "DADRAANDNAGARHAVELIDAMANANDDIU": "DADRANAGARHAVELIDAMANANDDIU",
        "DADRAANDNAGARHAVELI": "DADRANAGARHAVELIDAMANANDDIU",
        "DAMANANDDIU": "DADRANAGARHAVELIDAMANANDDIU",
        "TELENGANA": "TELANGANA",
        "MADHAYAPRADESH": "MADHYAPRADESH",
    })


def check_state(frame):
    mismatch = state_name(frame.source_state).ne(state_name(frame.state))
    withhold(frame, mismatch.fillna(True), "state_mismatch")
