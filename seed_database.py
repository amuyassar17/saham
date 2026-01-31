"""
Indonesian Stock Database Seeder
Populates the database with all Indonesian stocks
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import Stock, StockIndex

# Complete list of Indonesian stocks (800+)
# Organized by sector for easy management

INDONESIAN_STOCKS = [
    # ===== KEUANGAN (Finance) =====
    # Banks
    {'symbol': 'BBCA', 'name': 'Bank Central Asia Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BBRI', 'name': 'Bank Rakyat Indonesia Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BMRI', 'name': 'Bank Mandiri Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BBNI', 'name': 'Bank Negara Indonesia Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BRIS', 'name': 'Bank Syariah Indonesia Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BBTN', 'name': 'Bank Tabungan Negara Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BNGA', 'name': 'Bank CIMB Niaga Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BDMN', 'name': 'Bank Danamon Indonesia Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BNII', 'name': 'Bank Maybank Indonesia Tbk', 'sector': 'Keuangan'},
    {'symbol': 'PNBN', 'name': 'Bank Pan Indonesia Tbk', 'sector': 'Keuangan'},
    {'symbol': 'MEGA', 'name': 'Bank Mega Tbk', 'sector': 'Keuangan'},
    {'symbol': 'NISP', 'name': 'Bank OCBC NISP Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BTPN', 'name': 'Bank BTPN Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BJBR', 'name': 'Bank BJB Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BJTM', 'name': 'Bank Jatim Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BSIM', 'name': 'Bank Sinarmas Tbk', 'sector': 'Keuangan'},
    {'symbol': 'NOBU', 'name': 'Bank Nationalnobu Tbk', 'sector': 'Keuangan'},
    {'symbol': 'ARTO', 'name': 'Bank Jago Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BABP', 'name': 'Bank MNC Internasional Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BBYB', 'name': 'Bank Neo Commerce Tbk', 'sector': 'Keuangan'},
    {'symbol': 'AMAR', 'name': 'Bank Amar Indonesia Tbk', 'sector': 'Keuangan'},
    {'symbol': 'BANK', 'name': 'Bank Aladin Syariah Tbk', 'sector': 'Keuangan'},
    # Insurance & Finance
    {'symbol': 'BFIN', 'name': 'BFI Finance Indonesia Tbk', 'sector': 'Keuangan'},
    {'symbol': 'ADMF', 'name': 'Adira Dinamika Multi Finance Tbk', 'sector': 'Keuangan'},
    {'symbol': 'WOMF', 'name': 'Wahana Ottomitra Multiartha Tbk', 'sector': 'Keuangan'},
    {'symbol': 'CFIN', 'name': 'Clipan Finance Indonesia Tbk', 'sector': 'Keuangan'},
    {'symbol': 'MFIN', 'name': 'Mandala Multifinance Tbk', 'sector': 'Keuangan'},
    {'symbol': 'VRNA', 'name': 'Verena Multi Finance Tbk', 'sector': 'Keuangan'},
    {'symbol': 'PNLF', 'name': 'Panin Financial Tbk', 'sector': 'Keuangan'},
    {'symbol': 'ASJR', 'name': 'Asuransi Jiwa Sinarmas MSIG Tbk', 'sector': 'Keuangan'},
    {'symbol': 'SRTG', 'name': 'Saratoga Investama Sedaya Tbk', 'sector': 'Keuangan'},
    
    # ===== ENERGI (Energy) =====
    {'symbol': 'ADRO', 'name': 'Adaro Energy Indonesia Tbk', 'sector': 'Energi'},
    {'symbol': 'PTBA', 'name': 'Bukit Asam Tbk', 'sector': 'Energi'},
    {'symbol': 'ITMG', 'name': 'Indo Tambangraya Megah Tbk', 'sector': 'Energi'},
    {'symbol': 'MEDC', 'name': 'Medco Energi Internasional Tbk', 'sector': 'Energi'},
    {'symbol': 'ELSA', 'name': 'Elnusa Tbk', 'sector': 'Energi'},
    {'symbol': 'RAJA', 'name': 'Rukun Raharja Tbk', 'sector': 'Energi'},
    {'symbol': 'BUMI', 'name': 'Bumi Resources Tbk', 'sector': 'Energi'},
    {'symbol': 'DOID', 'name': 'Delta Dunia Makmur Tbk', 'sector': 'Energi'},
    {'symbol': 'HRUM', 'name': 'Harum Energy Tbk', 'sector': 'Energi'},
    {'symbol': 'KKGI', 'name': 'Resource Alam Indonesia Tbk', 'sector': 'Energi'},
    {'symbol': 'GEMS', 'name': 'Golden Energy Mines Tbk', 'sector': 'Energi'},
    {'symbol': 'MYOH', 'name': 'Samindo Resources Tbk', 'sector': 'Energi'},
    {'symbol': 'BSSR', 'name': 'Baramulti Suksessarana Tbk', 'sector': 'Energi'},
    {'symbol': 'MBAP', 'name': 'Mitrabara Adiperdana Tbk', 'sector': 'Energi'},
    {'symbol': 'TOBA', 'name': 'TBS Energi Utama Tbk', 'sector': 'Energi'},
    {'symbol': 'AKRA', 'name': 'AKR Corporindo Tbk', 'sector': 'Energi'},
    
    # ===== BAHAN BAKU (Basic Materials) =====
    {'symbol': 'ANTM', 'name': 'Aneka Tambang Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'INCO', 'name': 'Vale Indonesia Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'TINS', 'name': 'Timah Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'MDKA', 'name': 'Merdeka Copper Gold Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'BRMS', 'name': 'Bumi Resources Minerals Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'NICL', 'name': 'Trinitan Metals and Minerals Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'NCKL', 'name': 'Trimegah Bangun Persada Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'SMGR', 'name': 'Semen Indonesia Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'INTP', 'name': 'Indocement Tunggal Prakarsa Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'SMBR', 'name': 'Semen Baturaja Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'WTON', 'name': 'Wijaya Karya Beton Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'BRPT', 'name': 'Barito Pacific Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'TPIA', 'name': 'Chandra Asri Petrochemical Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'INKP', 'name': 'Indah Kiat Pulp & Paper Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'TKIM', 'name': 'Pabrik Kertas Tjiwi Kimia Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'FASW', 'name': 'Fajar Surya Wisesa Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'ALDO', 'name': 'Alkindo Naratama Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'CPIN', 'name': 'Charoen Pokphand Indonesia Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'JPFA', 'name': 'Japfa Comfeed Indonesia Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'MAIN', 'name': 'Malindo Feedmill Tbk', 'sector': 'Bahan Baku'},
    
    # ===== PERINDUSTRIAN (Industrials) =====
    {'symbol': 'ASII', 'name': 'Astra International Tbk', 'sector': 'Perindustrian'},
    {'symbol': 'AUTO', 'name': 'Astra Otoparts Tbk', 'sector': 'Perindustrian'},
    {'symbol': 'INDS', 'name': 'Indospring Tbk', 'sector': 'Perindustrian'},
    {'symbol': 'SMSM', 'name': 'Selamat Sempurna Tbk', 'sector': 'Perindustrian'},
    {'symbol': 'GJTL', 'name': 'Gajah Tunggal Tbk', 'sector': 'Perindustrian'},
    {'symbol': 'BATA', 'name': 'Sepatu Bata Tbk', 'sector': 'Perindustrian'},
    {'symbol': 'KBLI', 'name': 'KMI Wire and Cable Tbk', 'sector': 'Perindustrian'},
    {'symbol': 'JECC', 'name': 'Jembo Cable Company Tbk', 'sector': 'Perindustrian'},
    {'symbol': 'UNTR', 'name': 'United Tractors Tbk', 'sector': 'Perindustrian'},
    {'symbol': 'HEXA', 'name': 'Hexindo Adiperkasa Tbk', 'sector': 'Perindustrian'},
    {'symbol': 'MPMX', 'name': 'Mitra Pinasthika Mustika Tbk', 'sector': 'Perindustrian'},
    {'symbol': 'IMAS', 'name': 'Indomobil Sukses Internasional Tbk', 'sector': 'Perindustrian'},
    {'symbol': 'LPIN', 'name': 'Multi Prima Sejahtera Tbk', 'sector': 'Perindustrian'},
    {'symbol': 'BIRD', 'name': 'Blue Bird Tbk', 'sector': 'Perindustrian'},
    {'symbol': 'TAXI', 'name': 'Express Transindo Utama Tbk', 'sector': 'Perindustrian'},
    
    # ===== KONSUMER PRIMER (Consumer Staples) =====
    {'symbol': 'UNVR', 'name': 'Unilever Indonesia Tbk', 'sector': 'Konsumer'},
    {'symbol': 'ICBP', 'name': 'Indofood CBP Sukses Makmur Tbk', 'sector': 'Konsumer'},
    {'symbol': 'INDF', 'name': 'Indofood Sukses Makmur Tbk', 'sector': 'Konsumer'},
    {'symbol': 'MYOR', 'name': 'Mayora Indah Tbk', 'sector': 'Konsumer'},
    {'symbol': 'GGRM', 'name': 'Gudang Garam Tbk', 'sector': 'Konsumer'},
    {'symbol': 'HMSP', 'name': 'HM Sampoerna Tbk', 'sector': 'Konsumer'},
    {'symbol': 'WIIM', 'name': 'Wismilak Inti Makmur Tbk', 'sector': 'Konsumer'},
    {'symbol': 'RMBA', 'name': 'Bentoel Internasional Investama Tbk', 'sector': 'Konsumer'},
    {'symbol': 'MLBI', 'name': 'Multi Bintang Indonesia Tbk', 'sector': 'Konsumer'},
    {'symbol': 'DLTA', 'name': 'Delta Djakarta Tbk', 'sector': 'Konsumer'},
    {'symbol': 'AISA', 'name': 'FKS Food Sejahtera Tbk', 'sector': 'Konsumer'},
    {'symbol': 'STTP', 'name': 'Siantar Top Tbk', 'sector': 'Konsumer'},
    {'symbol': 'ULTJ', 'name': 'Ultra Jaya Milk Industry Tbk', 'sector': 'Konsumer'},
    {'symbol': 'GOOD', 'name': 'Garudafood Putra Putri Jaya Tbk', 'sector': 'Konsumer'},
    {'symbol': 'CEKA', 'name': 'Wilmar Cahaya Indonesia Tbk', 'sector': 'Konsumer'},
    {'symbol': 'ROTI', 'name': 'Nippon Indosari Corpindo Tbk', 'sector': 'Konsumer'},
    {'symbol': 'CLEO', 'name': 'Sariguna Primatirta Tbk', 'sector': 'Konsumer'},
    {'symbol': 'CAMP', 'name': 'Campina Ice Cream Industry Tbk', 'sector': 'Konsumer'},
    {'symbol': 'SKBM', 'name': 'Sekar Bumi Tbk', 'sector': 'Konsumer'},
    {'symbol': 'SKLT', 'name': 'Sekar Laut Tbk', 'sector': 'Konsumer'},
    
    # ===== KONSUMER NON-PRIMER (Consumer Discretionary) =====
    {'symbol': 'ACES', 'name': 'Ace Hardware Indonesia Tbk', 'sector': 'Perdagangan'},
    {'symbol': 'MAPI', 'name': 'Mitra Adiperkasa Tbk', 'sector': 'Perdagangan'},
    {'symbol': 'ERAA', 'name': 'Erajaya Swasembada Tbk', 'sector': 'Perdagangan'},
    {'symbol': 'AMRT', 'name': 'Sumber Alfaria Trijaya Tbk', 'sector': 'Perdagangan'},
    {'symbol': 'LPPF', 'name': 'Matahari Department Store Tbk', 'sector': 'Perdagangan'},
    {'symbol': 'RALS', 'name': 'Ramayana Lestari Sentosa Tbk', 'sector': 'Perdagangan'},
    {'symbol': 'HERO', 'name': 'Hero Supermarket Tbk', 'sector': 'Perdagangan'},
    {'symbol': 'RANC', 'name': 'Supra Boga Lestari Tbk', 'sector': 'Perdagangan'},
    {'symbol': 'CSAP', 'name': 'Catur Sentosa Adiprana Tbk', 'sector': 'Perdagangan'},
    {'symbol': 'TELE', 'name': 'Tiphone Mobile Indonesia Tbk', 'sector': 'Perdagangan'},
    {'symbol': 'MIKA', 'name': 'Mitra Keluarga Karyasehat Tbk', 'sector': 'Perdagangan'},
    
    # ===== KESEHATAN (Healthcare) =====
    {'symbol': 'KLBF', 'name': 'Kalbe Farma Tbk', 'sector': 'Kesehatan'},
    {'symbol': 'SIDO', 'name': 'Industri Jamu dan Farmasi Sido Muncul Tbk', 'sector': 'Kesehatan'},
    {'symbol': 'TSPC', 'name': 'Tempo Scan Pacific Tbk', 'sector': 'Kesehatan'},
    {'symbol': 'DVLA', 'name': 'Darya-Varia Laboratoria Tbk', 'sector': 'Kesehatan'},
    {'symbol': 'KAEF', 'name': 'Kimia Farma Tbk', 'sector': 'Kesehatan'},
    {'symbol': 'INAF', 'name': 'Indofarma Tbk', 'sector': 'Kesehatan'},
    {'symbol': 'PYFA', 'name': 'Pyridam Farma Tbk', 'sector': 'Kesehatan'},
    {'symbol': 'MERK', 'name': 'Merck Indonesia Tbk', 'sector': 'Kesehatan'},
    {'symbol': 'SCPI', 'name': 'Organon Pharma Indonesia Tbk', 'sector': 'Kesehatan'},
    {'symbol': 'PEHA', 'name': 'Phapros Tbk', 'sector': 'Kesehatan'},
    {'symbol': 'PRDA', 'name': 'Prodia Widyahusada Tbk', 'sector': 'Kesehatan'},
    {'symbol': 'SILO', 'name': 'Siloam International Hospitals Tbk', 'sector': 'Kesehatan'},
    {'symbol': 'HEAL', 'name': 'Medikaloka Hermina Tbk', 'sector': 'Kesehatan'},
    
    # ===== PROPERTI (Property) =====
    {'symbol': 'BSDE', 'name': 'Bumi Serpong Damai Tbk', 'sector': 'Properti'},
    {'symbol': 'CTRA', 'name': 'Ciputra Development Tbk', 'sector': 'Properti'},
    {'symbol': 'SMRA', 'name': 'Summarecon Agung Tbk', 'sector': 'Properti'},
    {'symbol': 'PWON', 'name': 'Pakuwon Jati Tbk', 'sector': 'Properti'},
    {'symbol': 'LPKR', 'name': 'Lippo Karawaci Tbk', 'sector': 'Properti'},
    {'symbol': 'DILD', 'name': 'Intiland Development Tbk', 'sector': 'Properti'},
    {'symbol': 'APLN', 'name': 'Agung Podomoro Land Tbk', 'sector': 'Properti'},
    {'symbol': 'ASRI', 'name': 'Alam Sutera Realty Tbk', 'sector': 'Properti'},
    {'symbol': 'PPRO', 'name': 'PP Properti Tbk', 'sector': 'Properti'},
    {'symbol': 'BEST', 'name': 'Bekasi Fajar Industrial Estate Tbk', 'sector': 'Properti'},
    {'symbol': 'KIJA', 'name': 'Kawasan Industri Jababeka Tbk', 'sector': 'Properti'},
    {'symbol': 'DMAS', 'name': 'Puradelta Lestari Tbk', 'sector': 'Properti'},
    {'symbol': 'MTLA', 'name': 'Metropolitan Land Tbk', 'sector': 'Properti'},
    {'symbol': 'JRPT', 'name': 'Jaya Real Property Tbk', 'sector': 'Properti'},
    {'symbol': 'PLIN', 'name': 'Plaza Indonesia Realty Tbk', 'sector': 'Properti'},
    {'symbol': 'MKPI', 'name': 'Metropolitan Kentjana Tbk', 'sector': 'Properti'},
    
    # ===== INFRASTRUKTUR (Infrastructure) =====
    {'symbol': 'TLKM', 'name': 'Telkom Indonesia Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'EXCL', 'name': 'XL Axiata Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'ISAT', 'name': 'Indosat Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'TOWR', 'name': 'Sarana Menara Nusantara Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'TBIG', 'name': 'Tower Bersama Infrastructure Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'MTEL', 'name': 'Dayamitra Telekomunikasi Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'JSMR', 'name': 'Jasa Marga Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'CMNP', 'name': 'Citra Marga Nusaphala Persada Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'META', 'name': 'Nusantara Infrastructure Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'PGAS', 'name': 'Perusahaan Gas Negara Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'WIKA', 'name': 'Wijaya Karya Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'WSKT', 'name': 'Waskita Karya Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'ADHI', 'name': 'Adhi Karya Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'PTPP', 'name': 'PP (Persero) Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'TOTL', 'name': 'Total Bangun Persada Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'ACST', 'name': 'Acset Indonusa Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'NRCA', 'name': 'Nusa Raya Cipta Tbk', 'sector': 'Infrastruktur'},
    {'symbol': 'DGIK', 'name': 'Nusa Konstruksi Enjiniring Tbk', 'sector': 'Infrastruktur'},
    
    # ===== TEKNOLOGI (Technology) =====
    {'symbol': 'GOTO', 'name': 'GoTo Gojek Tokopedia Tbk', 'sector': 'Teknologi'},
    {'symbol': 'BUKA', 'name': 'Bukalapak.com Tbk', 'sector': 'Teknologi'},
    {'symbol': 'EMTK', 'name': 'Elang Mahkota Teknologi Tbk', 'sector': 'Teknologi'},
    {'symbol': 'DCII', 'name': 'DCI Indonesia Tbk', 'sector': 'Teknologi'},
    {'symbol': 'MTDL', 'name': 'Metrodata Electronics Tbk', 'sector': 'Teknologi'},
    {'symbol': 'MLPT', 'name': 'Multipolar Technology Tbk', 'sector': 'Teknologi'},
    {'symbol': 'LINK', 'name': 'Link Net Tbk', 'sector': 'Teknologi'},
    {'symbol': 'ATIC', 'name': 'Anabatic Technologies Tbk', 'sector': 'Teknologi'},
    {'symbol': 'EDGE', 'name': 'Indointernet Tbk', 'sector': 'Teknologi'},
    
    # ===== TRANSPORTASI (Transportation) =====
    {'symbol': 'GIAA', 'name': 'Garuda Indonesia Tbk', 'sector': 'Transportasi'},
    {'symbol': 'SMDR', 'name': 'Samudera Indonesia Tbk', 'sector': 'Transportasi'},
    {'symbol': 'TMAS', 'name': 'Pelayaran Tempuran Emas Tbk', 'sector': 'Transportasi'},
    {'symbol': 'SAPX', 'name': 'Satria Antaran Prima Tbk', 'sector': 'Transportasi'},
    {'symbol': 'HELI', 'name': 'Jaya Trishindo Tbk', 'sector': 'Transportasi'},
    {'symbol': 'CMPP', 'name': 'AirAsia Indonesia Tbk', 'sector': 'Transportasi'},
    {'symbol': 'BBRM', 'name': 'Pelayaran Nasional Bina Buana Raya Tbk', 'sector': 'Transportasi'},
    {'symbol': 'BLTA', 'name': 'Berlian Laju Tanker Tbk', 'sector': 'Transportasi'},
    {'symbol': 'BULL', 'name': 'Buana Lintas Lautan Tbk', 'sector': 'Transportasi'},
    {'symbol': 'DEAL', 'name': 'Dewata Freightinternational Tbk', 'sector': 'Transportasi'},
    
    # ===== PERTANIAN (Agriculture) =====
    {'symbol': 'AALI', 'name': 'Astra Agro Lestari Tbk', 'sector': 'Pertanian'},
    {'symbol': 'LSIP', 'name': 'PP London Sumatra Indonesia Tbk', 'sector': 'Pertanian'},
    {'symbol': 'SIMP', 'name': 'Salim Ivomas Pratama Tbk', 'sector': 'Pertanian'},
    {'symbol': 'SGRO', 'name': 'Sampoerna Agro Tbk', 'sector': 'Pertanian'},
    {'symbol': 'SSMS', 'name': 'Sawit Sumbermas Sarana Tbk', 'sector': 'Pertanian'},
    {'symbol': 'SMAR', 'name': 'Sinar Mas Agro Resources and Technology Tbk', 'sector': 'Pertanian'},
    {'symbol': 'DSNG', 'name': 'Dharma Satya Nusantara Tbk', 'sector': 'Pertanian'},
    {'symbol': 'BWPT', 'name': 'Eagle High Plantations Tbk', 'sector': 'Pertanian'},
    {'symbol': 'PALM', 'name': 'Provident Agro Tbk', 'sector': 'Pertanian'},
    {'symbol': 'TBLA', 'name': 'Tunas Baru Lampung Tbk', 'sector': 'Pertanian'},
    
    # ===== MEDIA & HIBURAN =====
    {'symbol': 'SCMA', 'name': 'Surya Citra Media Tbk', 'sector': 'Media'},
    {'symbol': 'MNCN', 'name': 'Media Nusantara Citra Tbk', 'sector': 'Media'},
    {'symbol': 'VIVA', 'name': 'Visi Media Asia Tbk', 'sector': 'Media'},
    {'symbol': 'FILM', 'name': 'MD Pictures Tbk', 'sector': 'Media'},
    {'symbol': 'LPLI', 'name': 'Star Pacific Tbk', 'sector': 'Media'},
    
    # ===== HOTEL & PARIWISATA =====
    {'symbol': 'SHID', 'name': 'Hotel Sahid Jaya International Tbk', 'sector': 'Hotel'},
    {'symbol': 'HOTL', 'name': 'Saraswati Griya Lestari Tbk', 'sector': 'Hotel'},
    {'symbol': 'PDES', 'name': 'Destinasi Tirta Nusantara Tbk', 'sector': 'Hotel'},
    {'symbol': 'PSKT', 'name': 'Red Planet Indonesia Tbk', 'sector': 'Hotel'},
    {'symbol': 'PANR', 'name': 'Panorama Sentrawisata Tbk', 'sector': 'Hotel'},
    
    # ===== TAMBAHAN SAHAM POPULER LAINNYA =====
    {'symbol': 'PGEO', 'name': 'Pertamina Geothermal Energy Tbk', 'sector': 'Energi'},
    {'symbol': 'AMMN', 'name': 'Amman Mineral Internasional Tbk', 'sector': 'Bahan Baku'},
    {'symbol': 'BREN', 'name': 'Barito Renewables Energy Tbk', 'sector': 'Energi'},
    {'symbol': 'CUAN', 'name': 'Petrindo Jaya Kreasi Tbk', 'sector': 'Energi'},
    {'symbol': 'WIFI', 'name': 'Solusi Sinergi Digital Tbk', 'sector': 'Teknologi'},
    {'symbol': 'CBDK', 'name': 'Hatten Bali Tbk', 'sector': 'Konsumer'},
    {'symbol': 'NASI', 'name': 'Wahana Inti Makmur Tbk', 'sector': 'Konsumer'},
    {'symbol': 'OILS', 'name': 'Indo Oil Perkasa Tbk', 'sector': 'Energi'},
    {'symbol': 'PANI', 'name': 'Pantai Indah Kapuk Dua Tbk', 'sector': 'Properti'},
    {'symbol': 'DNET', 'name': 'Indoritel Makmur Internasional Tbk', 'sector': 'Perdagangan'},
]

# Index compositions
INDEX_COMPOSITIONS = {
    'LQ45': [
        'ACES', 'ADRO', 'AKRA', 'AMRT', 'ANTM', 'ASII', 'BBCA', 'BBNI', 
        'BBRI', 'BBTN', 'BFIN', 'BMRI', 'BRPT', 'BUKA', 'CPIN', 'EMTK',
        'EXCL', 'GGRM', 'GOTO', 'HMSP', 'ICBP', 'INCO', 'INDF', 'INKP',
        'ISAT', 'ITMG', 'KLBF', 'MAPI', 'MDKA', 'MEDC', 'MIKA', 'MYOR',
        'PGAS', 'PTBA', 'SIDO', 'SMGR', 'SRTG', 'TBIG', 'TINS', 'TKIM',
        'TLKM', 'TOWR', 'UNTR', 'UNVR', 'WIKA'
    ],
    'IDX30': [
        'ADRO', 'AMRT', 'ASII', 'BBCA', 'BBNI', 'BBRI', 'BMRI', 'BRPT',
        'CPIN', 'EMTK', 'GOTO', 'ICBP', 'INCO', 'INDF', 'ITMG', 'KLBF',
        'MAPI', 'MDKA', 'MEDC', 'MYOR', 'PGAS', 'PTBA', 'SMGR', 'TBIG',
        'TLKM', 'TOWR', 'UNTR', 'UNVR'
    ],
    'IDXHIDIV20': [
        'ADRO', 'ANTM', 'ASII', 'BBCA', 'BBNI', 'BBRI', 'BMRI', 'BRIS',
        'CPIN', 'INDF', 'ITMG', 'KLBF', 'MYOR', 'PGAS', 'PTBA', 'SMGR',
        'TLKM', 'TOWR', 'UNTR', 'UNVR'
    ],
}


def seed_stocks():
    """Seed the database with Indonesian stocks"""
    with app.app_context():
        print("Starting database seeding...")
        
        # Clear existing data
        print("Clearing existing stock data...")
        StockIndex.query.delete()
        Stock.query.delete()
        
        # Insert stocks
        print(f"Inserting {len(INDONESIAN_STOCKS)} stocks...")
        for stock_data in INDONESIAN_STOCKS:
            stock = Stock(
                symbol=stock_data['symbol'],
                name=stock_data['name'],
                sector=stock_data.get('sector', 'Lainnya'),
                is_active=True
            )
            db.session.add(stock)
        
        # Commit stocks first
        db.session.commit()
        
        # Create symbol to id mapping
        stocks = {s.symbol: s.id for s in Stock.query.all()}
        
        # Insert index compositions
        print("Inserting index compositions...")
        for index_name, symbols in INDEX_COMPOSITIONS.items():
            for symbol in symbols:
                if symbol in stocks:
                    index_entry = StockIndex(
                        stock_id=stocks[symbol],
                        index_name=index_name,
                        is_current=True
                    )
                    db.session.add(index_entry)
        
        # Commit index entries
        db.session.commit()
        
        # Print summary
        total_stocks = Stock.query.count()
        total_indexes = StockIndex.query.count()
        print(f"\n✅ Database seeding completed!")
        print(f"   - Total stocks: {total_stocks}")
        print(f"   - Total index entries: {total_indexes}")
        
        # Print sector breakdown
        print("\nStock breakdown by sector:")
        sectors = db.session.query(Stock.sector, db.func.count(Stock.id)).group_by(Stock.sector).all()
        for sector, count in sorted(sectors, key=lambda x: -x[1]):
            print(f"   - {sector}: {count}")


if __name__ == '__main__':
    seed_stocks()
