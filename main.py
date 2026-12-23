import streamlit as st
from datetime import date, timedelta
import pandas as pd

DENDA_PER_HARI = 1000
LAMA_PINJAM = 7


def rp(n):
    return "Rp" + f"{n:,}".replace(",", ".")


class Buku:
    def __init__(self, id_buku, judul, pengarang, kategori, stok):
        self.id = id_buku
        self.judul = judul
        self.pengarang = pengarang
        self.kategori = kategori
        self.stok = stok

    def cek_ketersediaan(self):
        return self.stok > 0


class Peminjaman:
    def __init__(self, id_pinjam, buku, tgl_pinjam, jatuh_tempo):
        self.id = id_pinjam
        self.buku = buku
        self.tgl_pinjam = tgl_pinjam
        self.jatuh_tempo = jatuh_tempo
        self.tgl_kembali = None
        self.denda = 0
        self.diperpanjang = False

    def aktif(self):
        return self.tgl_kembali is None

    def hitung_keterlambatan(self):
        akhir = self.tgl_kembali or date.today()
        return max(0, (akhir - self.jatuh_tempo).days)

    def hitung_denda(self):
        if self.tgl_kembali:
            return self.denda
        return self.hitung_keterlambatan() * DENDA_PER_HARI

    def perpanjang(self):
        if not self.aktif():
            return "Buku sudah dikembalikan."
        if self.diperpanjang:
            return "Perpanjangan hanya boleh satu kali."
        if self.hitung_keterlambatan() > 0:
            return "Buku terlambat. Kembalikan dulu."
        self.jatuh_tempo += timedelta(days=LAMA_PINJAM)
        self.diperpanjang = True
        return f"Diperpanjang sampai {self.jatuh_tempo}."


class Perpustakaan:
    def __init__(self):
        self.buku = []
        self.pinjaman = []
        self._next_buku = 1
        self._next_pinjam = 1

        data = [
            ("Rekayasa Perangkat Lunak", "Roger Pressman", "Teknologi", 3),
            ("Basis Data: Konsep dan Desain", "Abdul Kadir", "Teknologi", 2),
            ("Analisis dan Desain Sistem", "Kenneth Kendall", "Teknologi", 1),
            ("Laskar Pelangi", "Andrea Hirata", "Novel", 4),
            ("Bumi Manusia", "Pramoedya Ananta Toer", "Novel", 0),
            ("Sapiens", "Yuval Noah Harari", "Sejarah", 2),
        ]

        for j, p, k, s in data:
            self.tambah_buku(j, p, k, s)

        hari_ini = date.today()
        self._catat(
            self.cari_id(3),
            hari_ini - timedelta(days=10),
            hari_ini - timedelta(days=3)
        )
        self._catat(
            self.cari_id(4),
            hari_ini - timedelta(days=2),
            hari_ini + timedelta(days=5)
        )

    def tambah_buku(self, judul, pengarang, kategori, stok):
        b = Buku(self._next_buku, judul, pengarang, kategori, stok)
        self._next_buku += 1
        self.buku.append(b)
        return b

    def cari_id(self, id_buku):
        return next((b for b in self.buku if b.id == id_buku), None)

    def cari(self, kata):
        kata = kata.lower()
        return [
            b for b in self.buku
            if kata in (b.judul + " " + b.pengarang + " " + b.kategori).lower()
        ]

    def hapus_buku(self, id_buku):
        b = self.cari_id(id_buku)
        if not b:
            return "Buku tidak ditemukan."
        if any(p.buku is b and p.aktif() for p in self.pinjaman):
            return "Buku sedang dipinjam, tidak bisa dihapus."
        self.buku.remove(b)
        return "Buku berhasil dihapus."

    def _catat(self, buku, tgl_pinjam, jatuh_tempo):
        buku.stok -= 1
        p = Peminjaman(
            self._next_pinjam, buku, tgl_pinjam, jatuh_tempo
        )
        self._next_pinjam += 1
        self.pinjaman.append(p)
        return p

    def pinjam(self, id_buku):
        b = self.cari_id(id_buku)
        if not b:
            return "Buku tidak ditemukan."
        if not b.cek_ketersediaan():
            return "Stok habis."
        if any(p.buku is b and p.aktif() for p in self.pinjaman):
            return "Anda sudah meminjam buku ini."

        hari_ini = date.today()
        p = self._catat(
            b, hari_ini, hari_ini + timedelta(days=LAMA_PINJAM)
        )
        return f"Berhasil dipinjam. Jatuh tempo {p.jatuh_tempo}."

    def cari_pinjaman(self, id_pinjam):
        return next((p for p in self.pinjaman if p.id == id_pinjam), None)

    def kembalikan(self, id_pinjam):
        p = self.cari_pinjaman(id_pinjam)
        if not p or not p.aktif():
            return "Pinjaman aktif tidak ditemukan."

        p.denda = p.hitung_denda()
        p.tgl_kembali = date.today()
        p.buku.stok += 1

        if p.denda:
            return (
                f"Dikembalikan. Terlambat "
                f"{p.hitung_keterlambatan()} hari, "
                f"denda {rp(p.denda)}."
            )
        return "Dikembalikan tepat waktu."


# ---------- KONFIGURASI WEBSITE ----------

st.set_page_config(
    page_title="Perpustakaan Kampus",
    page_icon="📚",
    layout="wide"
)

# Menyimpan objek selama sesi pengguna berjalan
if "app" not in st.session_state:
    st.session_state.app = Perpustakaan()

app = st.session_state.app

st.title("Sistem Informasi Perpustakaan")
st.caption("Sistem Manajemen Perpustakaan Kampus")

# ---------- SIDEBAR ----------

st.sidebar.title("Menu Perpustakaan")

role = st.sidebar.selectbox(
    "Masuk sebagai",
    ["Anggota", "Petugas"]
)

if role == "Anggota":
    menu = st.sidebar.radio(
        "Navigasi",
        [
            "Dashboard",
            "Katalog Buku",
            "Pinjam Buku",
            "Pinjaman Saya",
            "Perpanjang",
            "Pengembalian",
            "Riwayat dan Denda"
        ]
    )
else:
    menu = st.sidebar.radio(
        "Navigasi",
        [
            "Dashboard",
            "Lihat Buku",
            "Tambah Buku",
            "Hapus Buku",
            "Semua Transaksi",
            "Proses Pengembalian",
            "Laporan"
        ]
    )

# ---------- DASHBOARD ----------

if menu == "Dashboard":
    aktif = [p for p in app.pinjaman if p.aktif()]

    terlambat = [
        p for p in aktif if p.hitung_keterlambatan() > 0
    ]

    total_stok = sum(b.stok for b in app.buku)
    total_denda = sum(
        p.hitung_denda() for p in app.pinjaman
    )

    st.subheader("Dashboard Perpustakaan")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Judul Buku", len(app.buku))
    c2.metric("Stok Tersedia", total_stok)
    c3.metric("Sedang Dipinjam", len(aktif))
    c4.metric("Terlambat", len(terlambat))

    st.divider()
    st.subheader("Informasi Perpustakaan")

    st.info(f"Total denda saat ini: {rp(total_denda)}")

    st.subheader("Daftar Buku")

    st.dataframe(
        pd.DataFrame([
            {
                "ID": b.id,
                "Judul": b.judul,
                "Pengarang": b.pengarang,
                "Kategori": b.kategori,
                "Stok": b.stok
            }
            for b in app.buku
        ]),
        use_container_width=True,
        hide_index=True
    )

# ---------- KATALOG / LIHAT BUKU ----------

elif menu in ["Katalog Buku", "Lihat Buku"]:
    st.subheader(" Katalog Buku")

    kata = st.text_input("Cari judul, pengarang, atau kategori")

    daftar = app.cari(kata) if kata else app.buku

    st.dataframe(
        pd.DataFrame([
            {
                "ID": b.id,
                "Judul": b.judul,
                "Pengarang": b.pengarang,
                "Kategori": b.kategori,
                "Stok": b.stok,
                "Status": "Tersedia" if b.stok > 0 else "Habis"
            }
            for b in daftar
        ]),
        use_container_width=True,
        hide_index=True
    )

# ---------- TAMBAH BUKU ----------

elif menu == "Tambah Buku":
    st.subheader("Tambah Buku")

    with st.form("form_tambah"):
        judul = st.text_input("Judul buku")
        pengarang = st.text_input("Nama pengarang")
        kategori = st.text_input("Kategori", value="Umum")
        stok = st.number_input("Jumlah stok", min_value=0, step=1)

        submit = st.form_submit_button("Simpan Buku")

        if submit:
            if not judul.strip() or not pengarang.strip():
                st.error("Judul dan pengarang wajib diisi.")
            else:
                app.tambah_buku(
                    judul.strip(),
                    pengarang.strip(),
                    kategori.strip() or "Umum",
                    int(stok)
                )
                st.success("Buku berhasil ditambahkan!")

# ---------- HAPUS BUKU ----------

elif menu == "Hapus Buku":
    st.subheader("Hapus Buku")

    if app.buku:
        pilihan = st.selectbox(
            "Pilih buku",
            app.buku,
            format_func=lambda b: f"{b.id} - {b.judul}"
        )

        if st.button("Hapus Buku", type="primary"):
            hasil = app.hapus_buku(pilihan.id)
            if hasil == "Buku dihapus.":
                st.success(hasil)
            else:
                st.error(hasil)
    else:
        st.info("Belum ada buku.")

# ---------- PINJAM BUKU ----------

elif menu == "Pinjam Buku":
    st.subheader("Peminjaman Buku")

    tersedia = [b for b in app.buku if b.stok > 0]

    if tersedia:
        pilihan = st.selectbox(
            "Pilih buku yang ingin dipinjam",
            tersedia,
            format_func=lambda b: f"{b.judul} (Stok: {b.stok})"
        )

        st.write(f"Lama peminjaman: {LAMA_PINJAM} hari")

        if st.button("Pinjam Sekarang", type="primary"):
            st.success(app.pinjam(pilihan.id))
    else:
        st.warning("Tidak ada buku yang tersedia.")

# ---------- PINJAMAN SAYA ----------

elif menu == "Pinjaman Saya":
    st.subheader("Pinjaman Aktif")

    daftar = [p for p in app.pinjaman if p.aktif()]

    st.dataframe(
        pd.DataFrame([
            {
                "ID Pinjaman": p.id,
                "Judul Buku": p.buku.judul,
                "Tanggal Pinjam": p.tgl_pinjam,
                "Jatuh Tempo": p.jatuh_tempo,
                "Keterlambatan": p.hitung_keterlambatan(),
                "Denda": rp(p.hitung_denda())
            }
            for p in daftar
        ]),
        use_container_width=True,
        hide_index=True
    )

# ---------- PERPANJANG ----------

elif menu == "Perpanjang":
    st.subheader("Perpanjangan Peminjaman")

    aktif = [p for p in app.pinjaman if p.aktif()]

    if aktif:
        pilihan = st.selectbox(
            "Pilih transaksi",
            aktif,
            format_func=lambda p: f"{p.id} - {p.buku.judul}"
        )

        if st.button("Perpanjang 7 Hari"):
            hasil = pilihan.perpanjang()
            if hasil.startswith("Diperpanjang"):
                st.success(hasil)
            else:
                st.warning(hasil)
    else:
        st.info("Tidak ada pinjaman aktif.")

# ---------- PENGEMBALIAN ----------

elif menu in ["Pengembalian", "Proses Pengembalian"]:
    st.subheader("Pengembalian Buku")

    aktif = [p for p in app.pinjaman if p.aktif()]

    if aktif:
        pilihan = st.selectbox(
            "Pilih pinjaman",
            aktif,
            format_func=lambda p: f"{p.id} - {p.buku.judul}"
        )

        denda = pilihan.hitung_denda()

        st.write(f"Jatuh tempo: {pilihan.jatuh_tempo}")
        st.write(f"Denda saat ini: {rp(denda)}")

        if st.button("Konfirmasi Pengembalian", type="primary"):
            hasil = app.kembalikan(pilihan.id)
            st.success(hasil)
    else:
        st.info("Tidak ada buku yang sedang dipinjam.")

# ---------- TRANSAKSI ----------

elif menu in ["Riwayat dan Denda", "Semua Transaksi"]:
    st.subheader("📑 Riwayat Transaksi")

    st.dataframe(
        pd.DataFrame([
            {
                "ID": p.id,
                "Buku": p.buku.judul,
                "Tanggal Pinjam": p.tgl_pinjam,
                "Jatuh Tempo": p.jatuh_tempo,
                "Tanggal Kembali": p.tgl_kembali or "-",
                "Status": "Aktif" if p.aktif() else "Dikembalikan",
                "Denda": rp(p.hitung_denda())
            }
            for p in app.pinjaman
        ]),
        use_container_width=True,
        hide_index=True
    )

    total = sum(p.hitung_denda() for p in app.pinjaman)
    st.info(f"Total denda: {rp(total)}")

# ---------- LAPORAN ----------

elif menu == "Laporan":
    st.subheader(" Laporan Perpustakaan")

    aktif = [p for p in app.pinjaman if p.aktif()]
    terlambat = [
        p for p in aktif if p.hitung_keterlambatan() > 0
    ]

    st.metric("Total Judul Buku", len(app.buku))
    st.metric("Eksemplar Tersedia", sum(b.stok for b in app.buku))
    st.metric("Sedang Dipinjam", len(aktif))
    st.metric("Terlambat", len(terlambat))
    st.metric(
        "Total Denda",
        rp(sum(p.hitung_denda() for p in app.pinjaman))
    )

st.sidebar.divider()
st.sidebar.caption("Sistem Informasi Perpustakaan Kampus")
