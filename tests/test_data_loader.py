import pytest
from data_loader import FILES, RAW_DIR, SENSOR_COLS, iter_chunks, parse_header


def _write(tmp_path, gas):
    p = tmp_path / "f.txt"
    p.write_text(f"Time (seconds), {gas} conc (ppm), Ethylene conc (ppm), sensor readings (16 channels) \n"
                 + "\n".join("0.00\t1.5\t2.5\t" + "\t".join(str(10 + i) for i in range(16)) for _ in range(3)))
    return p


@pytest.mark.parametrize("gas", ["CO", "Methane"])
def test_parse_header_reads_names_from_header(tmp_path, gas):
    cols = parse_header(_write(tmp_path, gas))
    assert cols[:3] == ["time_s", f"{gas.lower()}_ppm", "ethylene_ppm"] and cols[3:] == SENSOR_COLS and len(cols) == 19


def test_parse_header_rejects_garbage(tmp_path):
    p = tmp_path / "bad.txt"; p.write_text("hello\n1 2 3\n")
    with pytest.raises(ValueError):
        parse_header(p)


@pytest.mark.skipif(not (RAW_DIR / FILES["ethylene_CO"]).exists(), reason="data mentah tidak ada")
def test_real_file_first_chunk_shape_and_order():
    ch = next(iter_chunks("ethylene_CO", chunksize=1000))
    assert ch.shape == (1000, 19) and list(ch.columns)[1] == "co_ppm"
    assert ch["time_s"].is_monotonic_increasing and ch.isna().sum().sum() == 0
