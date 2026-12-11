import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

sns.set_theme(style="whitegrid")

# ------------------------------------------------------------------
# Konfigurasi halaman
# ------------------------------------------------------------------
st.set_page_config(page_title="Dashboard Bike Sharing 2011", page_icon="🚲", layout="wide")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

NAMA_BULAN = {1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun",
              7: "Jul", 8: "Agu", 9: "Sep", 10: "Okt", 11: "Nov", 12: "Des"}
NAMA_MUSIM = {1: "Musim Semi", 2: "Musim Panas", 3: "Musim Gugur", 4: "Musim Dingin"}
NAMA_CUACA = {1: "Cerah / Berawan Tipis", 2: "Berkabut / Mendung", 3: "Hujan / Salju Ringan"}
NAMA_HARI = {0: "Minggu", 1: "Senin", 2: "Selasa", 3: "Rabu", 4: "Kamis", 5: "Jumat", 6: "Sabtu"}
URUT_MUSIM = list(NAMA_MUSIM.values())
URUT_CUACA = list(NAMA_CUACA.values())
URUT_BULAN = list(NAMA_BULAN.values())


# ------------------------------------------------------------------
# Load data (hanya tahun 2011, yr == 0)
# ------------------------------------------------------------------
def cari_file(nama):
    for folder in (BASE_DIR, os.path.join(BASE_DIR, "data"), os.getcwd()):
        path = os.path.join(folder, nama)
        if os.path.exists(path):
            return path
    raise FileNotFoundError(f"File {nama} tidak ditemukan. Letakkan di folder yang sama dengan dashboard.py.")


@st.cache_data
def load_data():
    day = pd.read_csv(cari_file("day_data1.csv"))
    hour = pd.read_csv(cari_file("hour_data1.csv"))
    for df in (day, hour):
        df["dteday"] = pd.to_datetime(df["dteday"])
    day = day[day["yr"] == 0].copy()
    hour = hour[hour["yr"] == 0].copy()

    for df in (day, hour):
        df["bulan"] = df["mnth"].map(NAMA_BULAN)
        df["musim"] = df["season"].map(NAMA_MUSIM)
        df["cuaca"] = df["weathersit"].map(NAMA_CUACA)
        df["tipe_hari"] = df["workingday"].map({1: "Hari Kerja", 0: "Hari Non-Kerja"})
    return day, hour


day_df, hour_df = load_data()

# ------------------------------------------------------------------
# Sidebar: filter
# ------------------------------------------------------------------
with st.sidebar:
    st.header("🚲 Filter Data")
    st.caption("Data: Bike Sharing tahun 2011")

    tgl_min, tgl_max = day_df["dteday"].min().date(), day_df["dteday"].max().date()
    rentang = st.date_input("Rentang tanggal", value=(tgl_min, tgl_max),
                            min_value=tgl_min, max_value=tgl_max)
    if isinstance(rentang, tuple) and len(rentang) == 2:
        tgl_awal, tgl_akhir = rentang
    else:
        tgl_awal, tgl_akhir = tgl_min, tgl_max

    musim_pilih = st.multiselect("Musim", URUT_MUSIM, default=URUT_MUSIM)
    cuaca_pilih = st.multiselect("Kondisi cuaca", URUT_CUACA, default=URUT_CUACA)

    st.divider()
    st.markdown("**Khusus Pertanyaan 2**")
    tipe_pilih = st.multiselect("Tipe hari", ["Hari Kerja", "Hari Non-Kerja"],
                                default=["Hari Kerja", "Hari Non-Kerja"])
    jam_min, jam_max = st.slider("Rentang jam", 0, 23, (0, 23))


def terapkan_filter(df):
    mask = (
        (df["dteday"].dt.date >= tgl_awal) & (df["dteday"].dt.date <= tgl_akhir)
        & df["musim"].isin(musim_pilih) & df["cuaca"].isin(cuaca_pilih)
    )
    return df[mask]


day_f = terapkan_filter(day_df)
hour_f = terapkan_filter(hour_df)
hour_f = hour_f[hour_f["tipe_hari"].isin(tipe_pilih) & hour_f["hr"].between(jam_min, jam_max)]

# ------------------------------------------------------------------
# Header
# ------------------------------------------------------------------
st.title("🚲 Dashboard Analisis Bike Sharing 2011")
st.write("Dashboard ini menjawab dua pertanyaan bisnis sebagai dasar strategi operasional, "
         "layanan, dan pemasaran. Gunakan filter di sidebar untuk menelusuri data.")

if day_f.empty or hour_f.empty:
    st.warning("Tidak ada data untuk kombinasi filter yang dipilih. Silakan ubah filter di sidebar.")
    st.stop()

tab1, tab2 = st.tabs(["📅 Pertanyaan 1: Bulan, Musim & Cuaca", "⏰ Pertanyaan 2: Casual vs Registered"])

# ==================================================================
# TAB 1
# ==================================================================
with tab1:
    st.subheader("Pertanyaan 1")
    st.markdown("*Bagaimana pola jumlah penyewaan sepeda berdasarkan bulan, musim, dan kondisi cuaca "
                "selama tahun 2011, serta periode mana yang menunjukkan penyewaan tertinggi dan terendah?*")

    bulanan = (day_f.groupby(["mnth", "bulan"], as_index=False)["cnt"].sum().sort_values("mnth"))
    musiman = day_f.groupby("musim")["cnt"].agg(["sum", "mean"]).reindex(URUT_MUSIM).dropna()
    cuaca = day_f.groupby("cuaca")["cnt"].agg(["sum", "mean", "count"]).reindex(URUT_CUACA).dropna()

    bulan_tinggi = bulanan.loc[bulanan["cnt"].idxmax()]
    bulan_rendah = bulanan.loc[bulanan["cnt"].idxmin()]

    with st.container():
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Penyewaan", f"{day_f['cnt'].sum():,}")
        c2.metric("Rata-rata per Hari", f"{day_f['cnt'].mean():,.0f}")
        c3.metric("Bulan Tertinggi", bulan_tinggi["bulan"], f"{bulan_tinggi['cnt']:,}")
        c4.metric("Bulan Terendah", bulan_rendah["bulan"], f"{bulan_rendah['cnt']:,}", delta_color="inverse")

    # --- Per bulan
    st.markdown("#### Pola Penyewaan per Bulan")
    fig, ax = plt.subplots(figsize=(11, 4))
    warna = ["#2E86AB"] * len(bulanan)
    warna[bulanan["cnt"].values.argmax()] = "#2E7D32"
    warna[bulanan["cnt"].values.argmin()] = "#C62828"
    ax.bar(bulanan["bulan"], bulanan["cnt"], color=warna)
    ax.plot(bulanan["bulan"], bulanan["cnt"], color="#333", marker="o", linewidth=1.2)
    ax.set_xlabel("Bulan")
    ax.set_ylabel("Total Penyewaan")
    ax.set_title("Total Penyewaan Sepeda per Bulan (hijau = tertinggi, merah = terendah)")
    ax.yaxis.set_major_formatter(lambda x, _: f"{int(x):,}")
    st.pyplot(fig)
    plt.close(fig)

    # --- Musim & cuaca
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("#### Berdasarkan Musim")
        fig, ax = plt.subplots(figsize=(6, 4))
        sns.barplot(x=musiman.index, y=musiman["mean"], hue=musiman.index,
                    palette="viridis", legend=False, ax=ax)
        for i, v in enumerate(musiman["mean"]):
            ax.text(i, v, f"{v:,.0f}", ha="center", va="bottom", fontsize=9)
        ax.set_xlabel("")
        ax.set_ylabel("Rata-rata Penyewaan per Hari")
        ax.tick_params(axis="x", rotation=15)
        st.pyplot(fig)
        plt.close(fig)

    with col_b:
        st.markdown("#### Berdasarkan Kondisi Cuaca")
        fig, ax = plt.subplots(figsize=(6, 4))
        sns.barplot(x=cuaca.index, y=cuaca["mean"], hue=cuaca.index,
                    palette="coolwarm_r", legend=False, ax=ax)
        for i, v in enumerate(cuaca["mean"]):
            ax.text(i, v, f"{v:,.0f}", ha="center", va="bottom", fontsize=9)
        ax.set_xlabel("")
        ax.set_ylabel("Rata-rata Penyewaan per Hari")
        ax.tick_params(axis="x", rotation=15)
        st.pyplot(fig)
        plt.close(fig)

    # --- Heatmap bulan x cuaca
    st.markdown("#### Rata-rata Penyewaan Harian: Bulan × Kondisi Cuaca")
    pivot = (day_f.pivot_table(index="cuaca", columns="bulan", values="cnt", aggfunc="mean")
             .reindex(index=URUT_CUACA, columns=URUT_BULAN).dropna(how="all").dropna(axis=1, how="all"))
    fig, ax = plt.subplots(figsize=(11, 3))
    sns.heatmap(pivot, annot=True, fmt=".0f", cmap="YlGnBu", ax=ax, cbar_kws={"label": "Rata-rata/hari"})
    ax.set_xlabel("")
    ax.set_ylabel("")
    st.pyplot(fig)
    plt.close(fig)

    # --- Insight
    musim_tinggi, musim_rendah = musiman["mean"].idxmax(), musiman["mean"].idxmin()
    cuaca_tinggi, cuaca_rendah = cuaca["mean"].idxmax(), cuaca["mean"].idxmin()
    with st.expander("📌 Insight & Rekomendasi Strategi Operasional", expanded=True):
        st.markdown(f"""
- **Periode tertinggi:** bulan **{bulan_tinggi['bulan']}** ({bulan_tinggi['cnt']:,} penyewaan); 
  **terendah:** bulan **{bulan_rendah['bulan']}** ({bulan_rendah['cnt']:,} penyewaan).
- **Musim:** rata-rata harian tertinggi pada **{musim_tinggi}** ({musiman.loc[musim_tinggi, 'mean']:,.0f}/hari) 
  dan terendah pada **{musim_rendah}** ({musiman.loc[musim_rendah, 'mean']:,.0f}/hari).
- **Cuaca:** penyewaan paling tinggi saat **{cuaca_tinggi}** ({cuaca.loc[cuaca_tinggi, 'mean']:,.0f}/hari) 
  dan paling rendah saat **{cuaca_rendah}** ({cuaca.loc[cuaca_rendah, 'mean']:,.0f}/hari).

**Rekomendasi:** siapkan armada dan petugas penuh pada periode/musim puncak, jadwalkan perawatan 
dan relokasi sepeda pada periode rendah, serta pertimbangkan promo atau diskon saat cuaca kurang mendukung.
""")
    with st.expander("Lihat tabel data"):
        st.dataframe(bulanan.rename(columns={"mnth": "No. Bulan", "bulan": "Bulan", "cnt": "Total Penyewaan"}),
                     hide_index=True)

# ==================================================================
# TAB 2
# ==================================================================
with tab2:
    st.subheader("Pertanyaan 2")
    st.markdown("*Bagaimana perbedaan pola penyewaan antara pengguna casual dan registered berdasarkan jam "
                "serta hari kerja dan non-kerja, dan kapan masing-masing kelompok paling aktif?*")

    total_casual = hour_f["casual"].sum()
    total_reg = hour_f["registered"].sum()
    total_all = total_casual + total_reg

    jam_casual = hour_f.groupby("hr")["casual"].mean()
    jam_reg = hour_f.groupby("hr")["registered"].mean()
    puncak_casual, puncak_reg = jam_casual.idxmax(), jam_reg.idxmax()

    with st.container():
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Casual", f"{total_casual:,}", f"{total_casual / total_all:.1%} dari total")
        c2.metric("Total Registered", f"{total_reg:,}", f"{total_reg / total_all:.1%} dari total")
        c3.metric("Jam Puncak Casual", f"{puncak_casual:02d}:00", f"{jam_casual.max():.0f} rata-rata/jam")
        c4.metric("Jam Puncak Registered", f"{puncak_reg:02d}:00", f"{jam_reg.max():.0f} rata-rata/jam")

    # --- Pola per jam
    st.markdown("#### Rata-rata Penyewaan per Jam")
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(jam_casual.index, jam_casual.values, marker="o", color="#F57C00", label="Casual")
    ax.plot(jam_reg.index, jam_reg.values, marker="o", color="#1565C0", label="Registered")
    ax.axvline(puncak_casual, color="#F57C00", linestyle="--", alpha=.5)
    ax.axvline(puncak_reg, color="#1565C0", linestyle="--", alpha=.5)
    ax.set_xticks(range(jam_min, jam_max + 1))
    ax.set_xlabel("Jam")
    ax.set_ylabel("Rata-rata Penyewaan")
    ax.set_title("Pola Penyewaan per Jam: Casual vs Registered")
    ax.legend()
    st.pyplot(fig)
    plt.close(fig)

    # --- Hari kerja vs non-kerja
    st.markdown("#### Hari Kerja vs Hari Non-Kerja")
    pola = hour_f.groupby(["tipe_hari", "hr"])[["casual", "registered"]].mean().reset_index()
    col_a, col_b = st.columns(2)
    for kolom, jenis, warna in ((col_a, "casual", "#F57C00"), (col_b, "registered", "#1565C0")):
        with kolom:
            fig, ax = plt.subplots(figsize=(6, 4))
            sns.lineplot(data=pola, x="hr", y=jenis, hue="tipe_hari",
                         palette={"Hari Kerja": warna, "Hari Non-Kerja": "#757575"},
                         style="tipe_hari", marker="o", ax=ax)
            ax.set_title(f"Pengguna {jenis.capitalize()}")
            ax.set_xlabel("Jam")
            ax.set_ylabel("Rata-rata Penyewaan")
            ax.legend(title="")
            st.pyplot(fig)
            plt.close(fig)

    # --- Ringkasan per tipe hari
    col_c, col_d = st.columns(2)
    with col_c:
        st.markdown("#### Rata-rata per Jam menurut Tipe Hari")
        ringkas = hour_f.groupby("tipe_hari")[["casual", "registered"]].mean().round(1)
        fig, ax = plt.subplots(figsize=(6, 4))
        ringkas.plot(kind="bar", ax=ax, color=["#F57C00", "#1565C0"])
        ax.set_xlabel("")
        ax.set_ylabel("Rata-rata Penyewaan per Jam")
        ax.tick_params(axis="x", rotation=0)
        ax.legend(["Casual", "Registered"])
        st.pyplot(fig)
        plt.close(fig)
    with col_d:
        st.markdown("#### Komposisi Pengguna")
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.pie([total_casual, total_reg], labels=["Casual", "Registered"], autopct="%1.1f%%",
               colors=["#F57C00", "#1565C0"], startangle=90, wedgeprops={"width": 0.45})
        st.pyplot(fig)
        plt.close(fig)

    # --- Heatmap
    st.markdown("#### Heatmap Intensitas Penyewaan (Jam × Tipe Hari)")
    tab_c, tab_r = st.tabs(["Casual", "Registered"])
    for tab, jenis, cmap in ((tab_c, "casual", "Oranges"), (tab_r, "registered", "Blues")):
        with tab:
            hm = hour_f.pivot_table(index="tipe_hari", columns="hr", values=jenis, aggfunc="mean")
            fig, ax = plt.subplots(figsize=(11, 2.5))
            sns.heatmap(hm, annot=True, fmt=".0f", cmap=cmap, ax=ax, annot_kws={"size": 7})
            ax.set_xlabel("Jam")
            ax.set_ylabel("")
            st.pyplot(fig)
            plt.close(fig)

    # --- Insight
    def jam_puncak(tipe, kolom):
        s = hour_f[hour_f["tipe_hari"] == tipe].groupby("hr")[kolom].mean()
        return (s.idxmax(), s.max()) if not s.empty else (None, None)

    baris = []
    for tipe in ("Hari Kerja", "Hari Non-Kerja"):
        hc, vc = jam_puncak(tipe, "casual")
        hr_, vr = jam_puncak(tipe, "registered")
        if hc is not None:
            baris.append(f"- **{tipe}:** casual memuncak pukul **{hc:02d}:00** ({vc:.0f}/jam), "
                         f"registered memuncak pukul **{hr_:02d}:00** ({vr:.0f}/jam).")

    with st.expander("📌 Insight & Rekomendasi Strategi Layanan dan Pemasaran", expanded=True):
        st.markdown("\n".join(baris))
        st.markdown(f"""
- Secara keseluruhan pengguna **registered** mendominasi ({total_reg / total_all:.1%}), 
  sedangkan **casual** sebesar {total_casual / total_all:.1%}.

**Rekomendasi:**
- **Registered:** pola mengikuti jam komuter (pagi dan sore pada hari kerja) → pastikan ketersediaan sepeda 
  dan relokasi armada sebelum jam sibuk tersebut.
- **Casual:** lebih aktif siang hingga sore, terutama saat hari non-kerja → arahkan promo rekreasi, 
  paket akhir pekan, dan konversi ke keanggotaan pada waktu tersebut.
""")
    with st.expander("Lihat tabel data per jam"):
        tabel = hour_f.groupby("hr")[["casual", "registered"]].mean().round(1).reset_index()
        tabel.columns = ["Jam", "Rata-rata Casual", "Rata-rata Registered"]
        st.dataframe(tabel, hide_index=True)

st.caption("Sumber data: Bike Sharing Dataset (tahun 2011) • Dibuat dengan Streamlit")