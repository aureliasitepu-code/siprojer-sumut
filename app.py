import streamlit as st
import pandas as pd
import plotly.express as px
import psycopg2
from contextlib import closing

# =====================================
# KONFIGURASI WEBSITE
# =====================================

st.set_page_config(
    page_title="SIPROJER",
    page_icon="🍊",
    layout="wide"
)

st.markdown("""
<style>

.block-container {
    padding-top: 2rem;
}

div[data-testid="stMetric"] {
    background-color: #fff4e5;
    border: 1px solid #fed7aa;
    border-radius: 15px;
    padding: 18px;
}

div[data-testid="stMetric"] * {
    color: #78350f !important;
}

</style>
""", unsafe_allow_html=True)


# =====================================
# HEADER
# =====================================

st.title("🍊 SIPROJER")

st.subheader(
    "Sistem Informasi Produksi Jeruk "
    "Sumatera Utara"
)

st.caption(
    "Database Terintegrasi | Data Warehouse | "
    "Business Intelligence"
)


# =====================================
# KONEKSI DATABASE NEON
# =====================================

try:
    DATABASE_URL = st.secrets["DATABASE_URL"]

except Exception:
    st.error(
        "DATABASE_URL belum tersedia "
        "pada Streamlit Secrets."
    )
    st.stop()


@st.cache_data(ttl=60)
def ambil_data(uri):

    with closing(
        psycopg2.connect(
            uri,
            connect_timeout=20
        )
    ) as conn:

        with conn.cursor() as cur:

            cur.execute("""
                SELECT
                    kode_wilayah,
                    kabupaten,
                    tahun,
                    komoditas,
                    produksi_kg,
                    produksi_ton,
                    sumber_data,
                    wilayah_sumber,
                    updated_at
                FROM mart.vw_produksi_jeruk
                ORDER BY tahun, kabupaten
            """)

            hasil = cur.fetchall()

            kolom = [
                desc[0]
                for desc in cur.description
            ]

    return pd.DataFrame(
        hasil,
        columns=kolom
    )


try:

    df = ambil_data(DATABASE_URL)

except psycopg2.OperationalError:

    st.error(
        "Koneksi Neon gagal. "
        "Periksa DATABASE_URL pada Secrets."
    )
    st.stop()

except psycopg2.errors.InsufficientPrivilege:

    st.error(
        "Role belum memiliki hak akses "
        "membaca data mart."
    )
    st.stop()

except psycopg2.errors.UndefinedTable:

    st.error(
        "View mart.vw_produksi_jeruk "
        "belum tersedia."
    )
    st.stop()

except Exception as e:

    st.error(
        "Terjadi kesalahan: "
        + type(e).__name__
    )
    st.stop()


if df.empty:

    st.warning(
        "Data warehouse belum memiliki data."
    )
    st.stop()


df["produksi_kg"] = pd.to_numeric(
    df["produksi_kg"]
)

df["produksi_ton"] = pd.to_numeric(
    df["produksi_ton"]
)

st.success(
    "Berhasil terhubung ke database Neon."
)


def format_angka(nilai, desimal=0):

    return (
        f"{nilai:,.{desimal}f}"
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


# =====================================
# SIDEBAR DAN MENU
# =====================================

st.sidebar.title("🍊 SIPROJER")

menu = st.sidebar.radio(
    "Menu Navigasi",
    [
        "Dashboard",
        "Data Produksi",
        "Analisis Wilayah",
        "Data Warehouse",
        "Big Data & ETL",
        "Tentang Sistem"
    ]
)

st.sidebar.divider()

st.sidebar.header("Filter Data")

daftar_tahun = sorted(
    df["tahun"].unique()
)

tahun = st.sidebar.selectbox(
    "Pilih Tahun",
    daftar_tahun,
    index=len(daftar_tahun) - 1
)

daftar_kabupaten = sorted(
    df["kabupaten"].unique()
)

kabupaten = st.sidebar.multiselect(
    "Pilih Kabupaten",
    daftar_kabupaten,
    default=daftar_kabupaten
)

daftar_komoditas = sorted(
    df["komoditas"].unique()
)

komoditas = st.sidebar.multiselect(
    "Pilih Komoditas",
    daftar_komoditas,
    default=daftar_komoditas
)

data = df[
    (df["tahun"] == tahun) &
    (df["kabupaten"].isin(kabupaten)) &
    (df["komoditas"].isin(komoditas))
].copy()

if st.sidebar.button("Refresh Data Neon"):

    st.cache_data.clear()
    st.rerun()


# =====================================
# HALAMAN DASHBOARD
# =====================================

if menu == "Dashboard":

    st.header("Dashboard Produksi Jeruk")

    a, b, c, d = st.columns(4)

    a.metric(
        "Total Produksi (Kg)",
        format_angka(
            data["produksi_kg"].sum()
        )
    )

    b.metric(
        "Total Produksi (Ton)",
        format_angka(
            data["produksi_ton"].sum(), 3
        )
    )

    c.metric(
        "Jumlah Kabupaten",
        data["kabupaten"].nunique()
    )

    d.metric(
        "Jumlah Data",
        len(data)
    )

    st.divider()

    if data.empty:

        st.info("Tidak ada data pada filter.")

    else:

        ringkasan = (
            data.groupby(
                "kabupaten",
                as_index=False
            )["produksi_kg"]
            .sum()
            .sort_values(
                "produksi_kg",
                ascending=False
            )
        )

        kiri, kanan = st.columns(2)

        with kiri:

            fig = px.bar(
                ringkasan,
                x="kabupaten",
                y="produksi_kg",
                color="kabupaten",
                title="Produksi Jeruk per Kabupaten",
                labels={
                    "produksi_kg": "Produksi (Kg)",
                    "kabupaten": "Kabupaten"
                }
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with kanan:

            if ringkasan["produksi_kg"].sum() > 0:

                fig = px.pie(
                    ringkasan,
                    names="kabupaten",
                    values="produksi_kg",
                    hole=0.45,
                    title="Kontribusi Produksi Jeruk"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

        st.subheader("Ringkasan Produksi")

        st.dataframe(
            ringkasan,
            hide_index=True,
            use_container_width=True
        )


# =====================================
# HALAMAN DATA PRODUKSI
# =====================================

elif menu == "Data Produksi":

    st.header("Data Produksi Jeruk")

    cari = st.text_input(
        "Cari nama kabupaten"
    )

    tampil = data.copy()

    if cari:

        tampil = tampil[
            tampil["kabupaten"].str.contains(
                cari,
                case=False,
                regex=False,
                na=False
            )
        ]

    st.write("Jumlah data:", len(tampil))

    st.dataframe(
        tampil,
        hide_index=True,
        use_container_width=True
    )

    st.download_button(
        "Download Data CSV",
        tampil.to_csv(
            index=False
        ).encode("utf-8-sig"),
        "produksi_jeruk.csv",
        "text/csv"
    )


# =====================================
# HALAMAN ANALISIS WILAYAH
# =====================================

elif menu == "Analisis Wilayah":

    st.header("Analisis Produksi Antarwilayah")

    ringkasan = (
        data.groupby(
            "kabupaten",
            as_index=False
        )["produksi_kg"]
        .sum()
        .sort_values(
            "produksi_kg",
            ascending=False
        )
    )

    total = ringkasan["produksi_kg"].sum()

    if total > 0:

        ringkasan["kontribusi_persen"] = (
            ringkasan["produksi_kg"]
            / total * 100
        ).round(2)

    else:

        ringkasan["kontribusi_persen"] = 0

    fig = px.bar(
        ringkasan,
        x="produksi_kg",
        y="kabupaten",
        orientation="h",
        color="produksi_kg",
        color_continuous_scale="Oranges",
        title="Peringkat Produksi Jeruk"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        ringkasan,
        use_container_width=True,
        hide_index=True
    )

    if not ringkasan.empty:

        st.info(
            "Kabupaten dengan produksi tertinggi "
            "pada filter ini: "
            + str(ringkasan.iloc[0]["kabupaten"])
        )


# =====================================
# HALAMAN DATA WAREHOUSE
# =====================================

elif menu == "Data Warehouse":

    st.header("Data Warehouse Produksi Jeruk")

    st.markdown("""
    ### Arsitektur Data Warehouse

    Database Pusat → RAW → STAGING →
    WAREHOUSE → DATA MART

    Model data warehouse menggunakan
    Star Schema yang terdiri dari tabel
    dimensi dan tabel fakta produksi.
    """)

    struktur = pd.DataFrame({

        "Lapisan": [
            "RAW",
            "STAGING",
            "DIMENSION",
            "DIMENSION",
            "DIMENSION",
            "FACT",
            "DATA MART"
        ],

        "Tabel": [
            "raw.produksi_jeruk",
            "staging.stg_produksi_jeruk",
            "warehouse.dim_wilayah",
            "warehouse.dim_tahun",
            "warehouse.dim_komoditas",
            "warehouse.fact_produksi_jeruk",
            "mart.vw_produksi_jeruk"
        ],

        "Fungsi": [
            "Penyimpanan data mentah",
            "Validasi dan transformasi",
            "Dimensi wilayah",
            "Dimensi tahun",
            "Dimensi komoditas",
            "Fakta produksi jeruk",
            "Sumber informasi dashboard"
        ]

    })

    st.dataframe(
        struktur,
        hide_index=True,
        use_container_width=True
    )

    st.metric(
        "Jumlah Data Warehouse pada Data Mart",
        len(df)
    )

    st.subheader("Data Terintegrasi")

    st.dataframe(
        df,
        hide_index=True,
        use_container_width=True
    )


# =====================================
# HALAMAN BIG DATA & ETL
# =====================================

elif menu == "Big Data & ETL":

    st.header("Big Data dan Proses ETL")

    st.markdown("""
    ### Extract

    Mengambil data produksi jeruk dari
    database wilayah melalui Google Colab.

    ### Transform

    Membersihkan data, memeriksa kualitas
    data dan mengonversi kilogram
    menjadi ton.

    ### Load

    Memasukkan data ke database pusat,
    tabel dimensi, fakta dan data mart.
    """)

    a, b, c = st.columns(3)

    a.metric(
        "Volume Data Mart",
        len(df)
    )

    b.metric(
        "Jumlah Kabupaten",
        df["kabupaten"].nunique()
    )

    c.metric(
        "Jumlah Wilayah Sumber",
        df["wilayah_sumber"].nunique()
    )

    st.subheader("Data Quality")

    kualitas = pd.DataFrame({

        "Pemeriksaan": [
            "Kabupaten Kosong",
            "Produksi Kosong",
            "Produksi Negatif",
            "Tahun Kosong",
            "Duplikasi Wilayah-Tahun-Komoditas"
        ],

        "Jumlah Masalah": [

            df["kabupaten"].isna().sum(),

            df["produksi_kg"].isna().sum(),

            (df["produksi_kg"] < 0).sum(),

            df["tahun"].isna().sum(),

            df.duplicated(
                subset=[
                    "kode_wilayah",
                    "tahun",
                    "komoditas"
                ]
            ).sum()
        ]

    })

    st.dataframe(
        kualitas,
        hide_index=True,
        use_container_width=True
    )

    st.subheader("Data Lineage")

    sumber = (
        df.groupby(
            ["wilayah_sumber", "sumber_data"],
            dropna=False
        )
        .size()
        .reset_index(name="jumlah_data")
    )

    st.dataframe(
        sumber,
        hide_index=True,
        use_container_width=True
    )

    st.info(
        "Sistem ini merupakan prototipe "
        "arsitektur Big Data dan integrasi data. "
        "Pemrosesan Big Data berskala besar "
        "memerlukan volume serta infrastruktur "
        "tambahan."
    )


# =====================================
# HALAMAN TENTANG SISTEM
# =====================================

elif menu == "Tentang Sistem":

    st.header("Tentang SIPROJER")

    st.markdown("""
    SIPROJER merupakan Sistem Informasi
    Produksi Jeruk Sumatera Utara.

    ### Tujuan Sistem

    Mengintegrasikan, mengolah, dan
    memvisualisasikan data produksi jeruk
    berdasarkan kabupaten dan tahun.

    ### Teknologi yang Digunakan

    - Neon PostgreSQL
    - Google Colab
    - Python
    - GitHub
    - Streamlit
    - Plotly
    - Data Warehouse
    - Business Intelligence
    """)

    st.subheader("Sumber Data")

    st.dataframe(
        df[
            ["sumber_data", "wilayah_sumber"]
        ].drop_duplicates(),
        hide_index=True,
        use_container_width=True
    )


# =====================================
# FOOTER
# =====================================

st.divider()

st.caption(
    "SIPROJER | Sistem Informasi Produksi "
    "Jeruk Sumatera Utara"
)
