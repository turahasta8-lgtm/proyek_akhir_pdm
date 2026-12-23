from datetime import date, timedelta

DENDA_PER_HARI = 1000
LAMA_PINJAM = 7  # hari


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
            return "Buku terlambat. Kembalikan dulu dan bayar denda."
        self.jatuh_tempo += timedelta(days=LAMA_PINJAM)
        self.diperpanjang = True
        return f"Diperpanjang sampai {self.jatuh_tempo}."


class Perpustakaan:
    def __init__(self):
        self.buku = []
        self.pinjaman = []
        self._next_buku = 1
        self._next_pinjam = 1
        for j, p, k, s in [
            ("Rekayasa Perangkat Lunak", "Roger Pressman", "Teknologi", 3),
            ("Basis Data: Konsep dan Desain", "Abdul Kadir", "Teknologi", 2),
            ("Analisis dan Desain Sistem", "Kenneth Kendall", "Teknologi", 1),
            ("Laskar Pelangi", "Andrea Hirata", "Novel", 4),
            ("Bumi Manusia", "Pramoedya Ananta Toer", "Novel", 0),
            ("Sapiens", "Yuval Noah Harari", "Sejarah", 2),
        ]:
            self.tambah_buku(j, p, k, s)
        # contoh data: satu pinjaman terlambat 3 hari
        hari_ini = date.today()
        self._catat(self.cari_id(3), hari_ini - timedelta(days=10), hari_ini - timedelta(days=3))
        self._catat(self.cari_id(4), hari_ini - timedelta(days=2), hari_ini + timedelta(days=5))

    # --- buku ---
    def tambah_buku(self, judul, pengarang, kategori, stok):
        b = Buku(self._next_buku, judul, pengarang, kategori, stok)
        self._next_buku += 1
        self.buku.append(b)
        return b

    def cari_id(self, id_buku):
        return next((b for b in self.buku if b.id == id_buku), None)

    def cari(self, kata):
        kata = kata.lower()
        return [b for b in self.buku if kata in (b.judul + " " + b.pengarang + " " + b.kategori).lower()]

    def hapus_buku(self, id_buku):
        b = self.cari_id(id_buku)
        if not b:
            return "Buku tidak ditemukan."
        if any(p.buku is b and p.aktif() for p in self.pinjaman):
            return "Buku sedang dipinjam, tidak bisa dihapus."
        self.buku.remove(b)
        return "Buku dihapus."

    # --- transaksi ---
    def _catat(self, buku, tgl_pinjam, jatuh_tempo):
        buku.stok -= 1
        p = Peminjaman(self._next_pinjam, buku, tgl_pinjam, jatuh_tempo)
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
        p = self._catat(b, hari_ini, hari_ini + timedelta(days=LAMA_PINJAM))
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
            return f"Dikembalikan. Terlambat {p.hitung_keterlambatan()} hari, denda {rp(p.denda)}."
        return "Dikembalikan tepat waktu."


# ---------- tampilan terminal ----------
def tampil_buku(daftar):
    if not daftar:
        print("Tidak ada buku yang cocok.")
        return
    print(f"{'ID':<4}{'Judul':<34}{'Pengarang':<24}{'Kategori':<11}Stok")
    for b in daftar:
        print(f"{b.id:<4}{b.judul[:32]:<34}{b.pengarang[:22]:<24}{b.kategori:<11}{b.stok}")


def tampil_pinjaman(daftar):
    if not daftar:
        print("Belum ada data.")
        return
    print(f"{'ID':<4}{'Buku':<32}{'Pinjam':<12}{'Jatuh tempo':<13}{'Status'}")
    for p in daftar:
        if p.aktif():
            t = p.hitung_keterlambatan()
            status = f"TERLAMBAT {t} hari, denda {rp(t * DENDA_PER_HARI)}" if t else "Aktif"
        else:
            status = f"Kembali {p.tgl_kembali}" + (f", denda {rp(p.denda)}" if p.denda else "")
        print(f"{p.id:<4}{p.buku.judul[:30]:<32}{str(p.tgl_pinjam):<12}{str(p.jatuh_tempo):<13}{status}")


def baca_angka(teks):
    try:
        return int(input(teks).strip())
    except ValueError:
        return None


def menu_anggota(app):
    while True:
        print("\n== MENU ANGGOTA ==\n1. Cari/lihat katalog\n2. Pinjam buku\n3. Pinjaman saya\n"
              "4. Perpanjang\n5. Kembalikan buku\n6. Riwayat dan denda\n0. Keluar")
        pilih = input("Pilih: ").strip()
        if pilih == "1":
            tampil_buku(app.cari(input("Kata kunci (kosongkan untuk semua): ")))
        elif pilih == "2":
            tampil_buku(app.buku)
            n = baca_angka("ID buku yang dipinjam: ")
            print(app.pinjam(n) if n else "Masukkan angka ID.")
        elif pilih == "3":
            tampil_pinjaman([p for p in app.pinjaman if p.aktif()])
        elif pilih == "4":
            n = baca_angka("ID pinjaman: ")
            p = app.cari_pinjaman(n) if n else None
            print(p.perpanjang() if p else "Pinjaman tidak ditemukan.")
        elif pilih == "5":
            n = baca_angka("ID pinjaman: ")
            print(app.kembalikan(n) if n else "Masukkan angka ID.")
        elif pilih == "6":
            tampil_pinjaman(app.pinjaman)
            print("Total denda:", rp(sum(p.hitung_denda() for p in app.pinjaman)))
        elif pilih == "0":
            return
        else:
            print("Pilihan tidak dikenal.")


def menu_petugas(app):
    while True:
        print("\n== MENU PETUGAS ==\n1. Lihat buku\n2. Tambah buku\n3. Hapus buku\n"
              "4. Lihat semua transaksi\n5. Proses pengembalian\n6. Laporan\n0. Keluar")
        pilih = input("Pilih: ").strip()
        if pilih == "1":
            tampil_buku(app.buku)
        elif pilih == "2":
            j = input("Judul: ").strip()
            p = input("Pengarang: ").strip()
            k = input("Kategori: ").strip() or "Umum"
            s = baca_angka("Stok: ")
            if not j or not p or s is None or s < 0:
                print("Judul, pengarang, dan stok (angka 0 atau lebih) wajib diisi.")
            else:
                app.tambah_buku(j, p, k, s)
                print("Buku ditambahkan.")
        elif pilih == "3":
            n = baca_angka("ID buku: ")
            print(app.hapus_buku(n) if n else "Masukkan angka ID.")
        elif pilih == "4":
            tampil_pinjaman(app.pinjaman)
        elif pilih == "5":
            n = baca_angka("ID pinjaman: ")
            print(app.kembalikan(n) if n else "Masukkan angka ID.")
        elif pilih == "6":
            aktif = [p for p in app.pinjaman if p.aktif()]
            print(f"Judul buku       : {len(app.buku)}")
            print(f"Eksemplar tersedia: {sum(b.stok for b in app.buku)}")
            print(f"Sedang dipinjam  : {len(aktif)}")
            print(f"Terlambat        : {sum(1 for p in aktif if p.hitung_keterlambatan() > 0)}")
            print(f"Total denda      : {rp(sum(p.hitung_denda() for p in app.pinjaman))}")
        elif pilih == "0":
            return
        else:
            print("Pilihan tidak dikenal.")


def main():
    app = Perpustakaan()
    while True:
        print("\n=== PERPUSTAKAAN KAMPUS ===\n1. Masuk sebagai Anggota\n2. Masuk sebagai Petugas\n0. Keluar")
        pilih = input("Pilih: ").strip()
        if pilih == "1":
            menu_anggota(app)
        elif pilih == "2":
            menu_petugas(app)
        elif pilih == "0":
            print("Terima kasih.")
            break
        else:
            print("Pilihan tidak dikenal.")


if __name__ == "__main__":
    main()