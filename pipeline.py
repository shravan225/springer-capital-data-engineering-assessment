import os
import warnings
import pandas as pd
import pytz

warnings.filterwarnings("ignore")

DATA_DIR = os.environ.get("DATA_DIR", "DE Dataset - intern")
OUTPUT_DIR = os.environ.get("OUTPUT_DIR", "output")

os.makedirs(OUTPUT_DIR, exist_ok=True)

lead_logs = pd.read_csv(os.path.join(DATA_DIR, "lead_log.csv"))
paid_transactions = pd.read_csv(os.path.join(DATA_DIR, "paid_transactions.csv"))
referral_rewards = pd.read_csv(os.path.join(DATA_DIR, "referral_rewards.csv"))
user_logs = pd.read_csv(os.path.join(DATA_DIR, "user_logs.csv"))
user_referrals = pd.read_csv(os.path.join(DATA_DIR, "user_referral_logs.csv"))
user_referrals_main = pd.read_csv(os.path.join(DATA_DIR, "user_referrals.csv"))
user_referral_statuses = pd.read_csv(os.path.join(DATA_DIR, "user_referral_statuses.csv"))

all_dfs = {
    "lead_logs": lead_logs,
    "paid_transactions": paid_transactions,
    "referral_rewards": referral_rewards,
    "user_logs": user_logs,
    "user_referrals": user_referrals_main,
    "user_referral_logs": user_referrals,
    "user_referral_statuses": user_referral_statuses,
}

profiling_rows = []

for table_name, df in all_dfs.items():
    for col in df.columns:
        s = df[col]

        profiling_rows.append({
            "table": table_name,
            "column_name": col,
            "dtype": str(s.dtype),
            "null_count": int(s.isna().sum()),
            "null_pct": round(s.isna().sum() / len(df) * 100, 2),
            "distinct_count": int(s.nunique(dropna=True)),
            "sample_value": str(s.dropna().iloc[0])[:60] if s.notna().any() else "",
            "min_value": str(s.dropna().min())[:60] if s.notna().any() else "",
            "max_value": str(s.dropna().max())[:60] if s.notna().any() else "",
        })

profiling_df = pd.DataFrame(profiling_rows)

profiling_path = os.path.join(OUTPUT_DIR, "data_profiling.xlsx")

with pd.ExcelWriter(profiling_path, engine="openpyxl") as writer:
    profiling_df.to_excel(writer, sheet_name="All Tables", index=False)

print(f"Profiling saved: {profiling_path}")

lead_logs["created_at"] = pd.to_datetime(lead_logs["created_at"], utc=True, errors="coerce")
paid_transactions["transaction_at"] = pd.to_datetime(paid_transactions["transaction_at"], utc=True, errors="coerce")
referral_rewards["created_at"] = pd.to_datetime(referral_rewards["created_at"], utc=True, errors="coerce")

user_logs["membership_expired_date"] = pd.to_datetime(
    user_logs["membership_expired_date"],
    errors="coerce"
)

user_referrals_main["referral_at"] = pd.to_datetime(
    user_referrals_main["referral_at"],
    utc=True,
    errors="coerce"
)

user_referrals_main["updated_at"] = pd.to_datetime(
    user_referrals_main["updated_at"],
    utc=True,
    errors="coerce"
)

user_referrals["created_at"] = pd.to_datetime(
    user_referrals["created_at"],
    utc=True,
    errors="coerce"
)

user_referral_statuses["created_at"] = pd.to_datetime(
    user_referral_statuses["created_at"],
    utc=True,
    errors="coerce"
)

lead_logs["source_category"] = lead_logs["source_category"].astype(str).str.strip()
lead_logs["current_status"] = lead_logs["current_status"].astype(str).str.strip()
lead_logs["preferred_location"] = lead_logs["preferred_location"].astype(str).str.strip().str.upper()

paid_transactions["transaction_status"] = paid_transactions["transaction_status"].astype(str).str.strip().str.upper()
paid_transactions["transaction_type"] = paid_transactions["transaction_type"].astype(str).str.strip().str.upper()
paid_transactions["transaction_location"] = paid_transactions["transaction_location"].astype(str).str.strip().str.upper()

user_logs["homeclub"] = user_logs["homeclub"].astype(str).str.strip().str.upper()

referral_rewards["num_reward_days"] = (
    referral_rewards["reward_value"]
    .astype(str)
    .str.extract(r"(\d+)")[0]
    .astype(float)
)

url_dedup = (
    user_referrals
    .sort_values("created_at", ascending=False)
    .drop_duplicates(subset="user_referral_id", keep="first")
)

ul_dedup = (
    user_logs
    .sort_values("id", ascending=False)
    .drop_duplicates(subset="user_id", keep="first")
)

ll_dedup = (
    lead_logs
    .sort_values("created_at", ascending=False)
    .drop_duplicates(subset="lead_id", keep="first")
)

urs_slim = user_referral_statuses[
    ["id", "description"]
].rename(columns={
    "id": "user_referral_status_id",
    "description": "referral_status"
})

df = user_referrals_main.merge(
    urs_slim,
    on="user_referral_status_id",
    how="left"
)

rr_slim = referral_rewards[
    ["id", "num_reward_days"]
].rename(columns={
    "id": "referral_reward_id"
})

df = df.merge(
    rr_slim,
    on="referral_reward_id",
    how="left"
)

url_slim = url_dedup[
    ["user_referral_id", "created_at", "is_reward_granted"]
].rename(columns={
    "user_referral_id": "referral_id",
    "created_at": "reward_granted_at"
})

df = df.merge(
    url_slim,
    on="referral_id",
    how="left"
)

pt_slim = paid_transactions[[
    "transaction_id",
    "transaction_status",
    "transaction_at",
    "transaction_location",
    "timezone_transaction",
    "transaction_type"
]]

df = df.merge(
    pt_slim,
    on="transaction_id",
    how="left"
)

ul_slim = ul_dedup[[
    "user_id",
    "name",
    "phone_number",
    "homeclub",
    "timezone_homeclub",
    "membership_expired_date",
    "is_deleted"
]].rename(columns={
    "user_id": "referrer_id",
    "name": "referrer_name",
    "phone_number": "referrer_phone_number",
    "homeclub": "referrer_homeclub",
    "timezone_homeclub": "referrer_timezone",
    "membership_expired_date": "referrer_membership_expired",
    "is_deleted": "referrer_is_deleted",
})

df = df.merge(
    ul_slim,
    on="referrer_id",
    how="left"
)

ll_slim = ll_dedup[
    ["lead_id", "source_category"]
].rename(columns={
    "lead_id": "referee_id",
    "source_category": "lead_source_category"
})

df = df.merge(
    ll_slim,
    on="referee_id",
    how="left"
)

df = df.drop_duplicates(subset=["referral_id"]).reset_index(drop=True)

df["referral_source_category"] = df.apply(
    lambda row:
        "Online"
        if str(row["referral_source"]).strip().lower() == "user sign up"
        else (
            "Offline"
            if str(row["referral_source"]).strip().lower() == "draft transaction"
            else (
                row["lead_source_category"]
                if pd.notna(row["lead_source_category"])
                else "Unknown"
            )
        ),
    axis=1
)

for col in [
    "referrer_name",
    "referee_name",
    "referral_status",
    "referral_source",
    "referral_source_category"
]:
    df[col] = (
        df[col]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.title()
        .replace("", pd.NA)
    )

df["transaction_status"] = (
    df["transaction_status"]
    .fillna("")
    .astype(str)
    .str.upper()
)

df["transaction_type"] = (
    df["transaction_type"]
    .fillna("")
    .astype(str)
    .str.upper()
)

df["transaction_location"] = (
    df["transaction_location"]
    .fillna("")
    .astype(str)
    .str.upper()
)

def convert_to_local(utc_series, tz_series):
    result = []

    for ts, tz_str in zip(utc_series, tz_series):
        try:
            local_tz = pytz.timezone(str(tz_str).strip())
            result.append(ts.astimezone(local_tz).replace(tzinfo=None))
        except:
            result.append(pd.NaT)

    return pd.Series(result, index=utc_series.index)

tz_ref = df["referrer_timezone"].fillna("Asia/Jakarta")
tz_tx = df["timezone_transaction"].fillna("Asia/Jakarta")

df["referral_at"] = convert_to_local(df["referral_at"], tz_ref)
df["updated_at"] = convert_to_local(df["updated_at"], tz_ref)
df["transaction_at"] = convert_to_local(df["transaction_at"], tz_tx)
df["reward_granted_at"] = convert_to_local(df["reward_granted_at"], tz_ref)

has_reward = df["num_reward_days"].notna() & (df["num_reward_days"] > 0)

has_tx_id = df["transaction_id"].notna()

tx_paid = df["transaction_status"].eq("PAID")

tx_new = df["transaction_type"].eq("NEW")

status_berhasil = df["referral_status"].eq("Berhasil")

status_pending_fail = df["referral_status"].isin([
    "Menunggu",
    "Tidak Berhasil"
])

tx_after_ref = (
    df["transaction_at"].notna()
    & df["referral_at"].notna()
    & (df["transaction_at"] > df["referral_at"])
)

tx_before_ref = (
    df["transaction_at"].notna()
    & df["referral_at"].notna()
    & (df["transaction_at"] < df["referral_at"])
)

same_month_flag = df.apply(
    lambda row:
        pd.notna(row["referral_at"])
        and pd.notna(row["transaction_at"])
        and row["referral_at"].month == row["transaction_at"].month
        and row["referral_at"].year == row["transaction_at"].year,
    axis=1
)

membership_ok = df.apply(
    lambda row:
        pd.notna(row["referrer_membership_expired"])
        and pd.notna(row["transaction_at"])
        and row["referrer_membership_expired"] >= row["transaction_at"],
    axis=1
)

referrer_not_deleted = df["referrer_is_deleted"].fillna(True).eq(False)

reward_granted = df["is_reward_granted"].fillna(False).eq(True)

valid_1 = (
    has_reward
    & status_berhasil
    & has_tx_id
    & tx_paid
    & tx_new
    & tx_after_ref
    & same_month_flag
    & membership_ok
    & referrer_not_deleted
    & reward_granted
)

valid_2 = status_pending_fail & ~has_reward

inv_1 = has_reward & ~status_berhasil
inv_2 = has_reward & ~has_tx_id
inv_3 = ~has_reward & has_tx_id & tx_paid & tx_after_ref
inv_4 = status_berhasil & ~has_reward
inv_5 = tx_before_ref

df["is_business_logic_valid"] = valid_1 | valid_2

df["fraud_reason"] = df.apply(
    lambda row: "; ".join(filter(None, [
        "I1: reward given but status not Berhasil" if inv_1.loc[row.name] else "",
        "I2: reward given but no transaction_id" if inv_2.loc[row.name] else "",
        "I3: no reward despite paid transaction" if inv_3.loc[row.name] else "",
        "I4: status Berhasil but no reward" if inv_4.loc[row.name] else "",
        "I5: transaction occurred before referral" if inv_5.loc[row.name] else "",
    ])) if not df.loc[row.name, "is_business_logic_valid"] else "",
    axis=1
)

df = df.drop_duplicates(subset=["referral_id"]).reset_index(drop=True)

df["referral_details_id"] = df.index + 1

df["num_reward_days"] = pd.to_numeric(
    df["num_reward_days"],
    errors="coerce"
).astype("Int64")

for col in [
    "referral_at",
    "updated_at",
    "transaction_at",
    "reward_granted_at"
]:
    df[col] = (
        pd.to_datetime(df[col], errors="coerce")
        .dt.strftime("%Y-%m-%d %H:%M:%S")
    )

report = df[[
    "referral_details_id",
    "referral_id",
    "referral_source",
    "referral_source_category",
    "referral_at",
    "referrer_id",
    "referrer_name",
    "referrer_phone_number",
    "referrer_homeclub",
    "referee_id",
    "referee_name",
    "referee_phone",
    "referral_status",
    "num_reward_days",
    "transaction_id",
    "transaction_status",
    "transaction_at",
    "transaction_location",
    "transaction_type",
    "updated_at",
    "reward_granted_at",
    "is_business_logic_valid",
    "fraud_reason",
]]

report = report.drop_duplicates(subset=["referral_id"]).reset_index(drop=True)

report["referral_details_id"] = report.index + 1

report_path = os.path.join(
    OUTPUT_DIR,
    "referral_report.csv"
)

report.to_csv(report_path, index=False)

print(f"Report saved: {report_path} ({len(report)} rows)")
print(report.head())