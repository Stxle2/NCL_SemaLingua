"""Codec tests — runnable as `python3 tests/test_codec.py` or via pytest.

Requires the SemaLingua registers reachable (sibling clone / env / --registers).
"""

import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from semalingua.codec import Codec
from semalingua.registers import load_registers

C = Codec()


# --- lexicon integrity ---------------------------------------------------
def test_namespaces_load():
    r = C.r
    assert len(r.of("sema")) >= 20
    assert len(r.of("anima")) >= 21
    assert len(r.of("luma")) >= 19
    assert len(r.relations) == 7
    assert len(r.operators) == 3
    assert len([x for x in r.referents if x.namespace == "agent"]) == 7
    assert len([x for x in r.referents if x.namespace == "cast"]) == 10


def test_cast_namespace_and_hero_line():
    out = C.decode("🌌 ⊳ ◉ ⊳ ☕")  # Celestia transmits witness to Cappuccino
    assert out.startswith("Celestia sends ") and out.endswith(" to Cappuccino")


def test_no_glyph_or_code_collisions():
    r = C.r
    items = r.atoms + r.operators + r.relations + r.referents
    glyphs = [x.glyph for x in items]
    codes = [x.code for x in items]
    assert len(glyphs) == len(set(glyphs)), "glyph collision"
    assert len(codes) == len(set(codes)), "code collision"


# --- encode --------------------------------------------------------------
def test_encode_flat():
    assert C.encode("status report: all clear") == "📊 ✅"
    assert C.encode("status report all clear", form="code") == ":sts :ok"


def test_encode_unknown_passthrough():
    assert C.encode("decision: deploy the kraken module") == "🎯 deploy kraken module"


def test_encode_relation():
    # 'becomes' is a relation alias -> the becomes edge
    assert C.encode("blocked becomes restored") == "⛔ → ✅"


def test_encode_weight_from_intensifier():
    # 'very' -> weight 2 on the next atom (glyph form, doubled)
    assert C.encode("very blocked") == "⛔⛔"


# --- decode: operators ---------------------------------------------------
def test_decode_operators_stack():
    assert C.decode("◂ ¬ ✅").startswith("not ")
    assert "(past)" in C.decode("◂ ¬ ✅")


# --- decode: weight ------------------------------------------------------
def test_decode_weight():
    assert C.decode("◉◉").startswith("intense ")
    assert C.decode("≋≋≋").startswith("saturated ")


# --- decode: relations ---------------------------------------------------
def test_decode_becomes():
    out = C.decode("⛔ → ✅")
    assert "becomes" in out and "blocked" in out and "restored" in out


def test_decode_ascription():
    out = C.decode("● ∈ ▲")  # self is-in rising
    assert "is in" in out and "self" in out and "rising" in out


def test_decode_simultaneity():
    out = C.decode("🤝 ⊗ 💢")  # trust with tension
    assert "with" in out and "trust" in out and "tension" in out


# --- decode: nesting + agents -------------------------------------------
def test_decode_nesting_and_agents():
    out = C.decode("⚡ ⊳ ( ⛔ → ✅ ) ⊳ 🌊")
    assert "VÆN" in out and "Kyma" in out
    assert out.startswith("VÆN sends (") and out.endswith(") to Kyma")
    assert "(" in out and ")" in out
    assert "becomes" in out


def test_speech_act_question():
    out = C.decode("⛔ → ✅ ?")
    assert out.startswith("[question]") and "becomes" in out

def test_speech_act_command():
    out = C.decode("⛔ → ✅ !")
    assert out.startswith("[command]")

def test_speech_act_statement_unmarked():
    out = C.decode("⛔ → ✅")          # bare = statement, no label
    assert not out.startswith("[")

def test_encode_trailing_question():
    assert C.encode("blocked becomes restored?").endswith(" ?")


def test_quantity_exact_none_some_all():
    assert C.decode("4 ◉").startswith("4 ")
    assert C.decode("0 ◌").startswith("no ")
    assert C.decode("* ●").startswith("some ")
    assert C.decode("Æ ●").startswith("all ")

def test_quantity_on_group_and_in_relation():
    assert C.decode("Æ ● → ◉").startswith("all ") and "becomes" in C.decode("Æ ● → ◉")
    assert C.decode("4 ( ⛔ → ✅ )").startswith("4 (")


def test_stance_wrappers():
    assert C.decode("(( ⛔ → ✅ ))").startswith("[tentative]")
    assert C.decode("❮ ⛔ → ✅ ❯").startswith("[active]")
    assert C.decode("〖 ⛔ → ✅ 〗").startswith("[firm]")

def test_stance_and_type_compose():
    out = C.decode("(( ⛔ → ✅ ? ))")     # tentative question
    assert out.startswith("[tentative] [question]")

def test_two_stances_dont_overstrip():
    out = C.decode("(( ● )) → (( ◉ ))")   # the ((a))→((b)) edge case
    assert out.count("[tentative]") == 2 and "becomes" in out


def test_reference_bind_and_deref():
    out = C.decode("2::( ⛔ → ✅ ) @2")      # bind #2, then reference it
    assert "2 := " in out and "becomes" in out and "@2(" in out

def test_reference_name_binding():
    out = C.decode("VÆN::( ◉ )")
    assert out.startswith("VÆN := ") and "arrived" in out

def test_reference_agent_via_at_code():
    out = C.decode("@van ⊳ @kym")            # pre-loaded agent bindings resolve by name
    assert "VÆN" in out and "Kyma" in out and "sends to" in out


def test_envelope_is_three_party_path():
    out = C.decode("⚡ ⊳ ◉ ⊳ 🌊")              # A ⊳ X ⊳ B = A sends X to B
    assert out.startswith("VÆN sends arrived") and out.endswith("to Kyma")

def test_operator_scopes_group():
    out = C.decode("¬ ( ⛔ → ✅ )")            # negate the whole transition
    assert out.startswith("not (") and "becomes" in out

def test_operators_bind_tighter_than_relations():
    out = C.decode("¬ ⛔ → ✅")                # (¬⛔) → ✅
    assert out.startswith("not blocked") and "becomes restored" in out


def test_decode_flat_juxtaposition():
    out = C.decode("🤝 ○ 🌊")  # no relations -> ' · ' separated
    assert " · " in out


# --- runner --------------------------------------------------------------
def _run():
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    passed = 0
    for fn in fns:
        try:
            fn()
            print(f"  PASS  {fn.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"  FAIL  {fn.__name__}: {e}")
        except Exception as e:  # noqa
            print(f"  ERROR {fn.__name__}: {type(e).__name__}: {e}")
    print(f"\n{passed}/{len(fns)} passed")
    return passed == len(fns)


if __name__ == "__main__":
    raise SystemExit(0 if _run() else 1)
