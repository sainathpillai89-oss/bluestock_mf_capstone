from pathlib import Path
import time
import pandas as pd
import requests

SCHEMES = {
    "hdfc_top_100_direct": "125497",
    "sbi_bluechip": "119551",
    "icici_bluechip": "120503",
    "nippon_large_cap": "118632",
    "axis_bluechip": "119092",
    "kotak_bluechip": "120841",
}

def fetch_scheme(code: str) -> pd.DataFrame:
    url = f"https://api.mfapi.in/mf/{code}"
    response = requests.get(url, timeout=20)
    response.raise_for_status()
    payload = response.json()

    df = pd.DataFrame(payload.get("data", []))
    meta = payload.get("meta", {})
    df["scheme_code"] = str(meta.get("scheme_code", code))
    df["scheme_name"] = meta.get("scheme_name", "")
    df["fund_house"] = meta.get("fund_house", "")
    return df

def main() -> None:
    out_dir = Path("data/raw")
    out_dir.mkdir(parents=True, exist_ok=True)

    frames = []
    for name, code in SCHEMES.items():
        df = fetch_scheme(code)
        df.to_csv(out_dir / f"mfapi_{code}_{name}.csv", index=False)
        frames.append(df)
        print(f"Saved {code} ({name}) -> {len(df)} rows")
        time.sleep(0.4)

    combined = pd.concat(frames, ignore_index=True)
    combined.to_csv(out_dir / "mfapi_key_schemes_raw.csv", index=False)
    print("Done fetching live NAVs.")

if __name__ == "__main__":
    main()
