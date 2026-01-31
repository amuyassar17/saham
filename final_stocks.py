"""
Final batch of Indonesian stocks to complete ~950 emiten
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import Stock

# Final batch of stocks (newer listings and lesser-known companies)
FINAL_STOCKS = """
AADI,PT Adaro Andalan Indonesia Tbk,Energi
ABBA,Mahaka Media Tbk,Media
ABDA,Asuransi Bina Dana Arta Tbk,Keuangan
ABMM,ABM Investama Tbk,Energi
ACRO,PT Samcro Hyosung Adilestari Tbk,Perindustrian
ADCP,Adhi Commuter Properti Tbk,Properti
ADMR,Adaro Minerals Indonesia Tbk,Bahan Baku
AGAR,Asia Sejahtera Mina Tbk,Konsumer
AGII,Aneka Gas Industri Tbk,Bahan Baku
AGRO,Bank Raya Indonesia Tbk,Keuangan
AGRS,Bank IBK Indonesia Tbk,Keuangan
AHAP,Asuransi Harta Aman Pratama Tbk,Keuangan
AIMS,Akbar Indo Makmur Stimec Tbk,Perdagangan
AKKU,Anugerah Kagum Karya Utama Tbk,Properti
AKSI,Mineral Sumberdaya Mandiri Tbk,Bahan Baku
ALII,Ancara Logistics Indonesia Tbk,Transportasi
ALKA,Alakasa Industrindo Tbk,Bahan Baku
ALMI,Alumindo Light Metal Industry Tbk,Bahan Baku
ALTO,Tri Banyan Tirta Tbk,Konsumer
AMAN,Makmur Berkah Amanda Tbk,Properti
AMIN,Ateliers Mecaniques D Indonesie Tbk,Perindustrian
AMMS,Agung Menjangan Mas Tbk,Properti
ANDI,Andira Agro Tbk,Pertanian
ANJT,Austindo Nusantara Jaya Tbk,Pertanian
APEX,Apexindo Pratama Duta Tbk,Energi
APIC,Pacific Strategic Financial Tbk,Keuangan
APII,Arita Prima Indonesia Tbk,Perdagangan
APLI,Asiaplast Industries Tbk,Bahan Baku
ARCI,Archi Indonesia Tbk,Bahan Baku
ARGO,Argo Pantes Tbk,Perindustrian
ARII,Atlas Resources Tbk,Energi
ARKA,Arkha Jayanti Persada Tbk,Transportasi
ARMY,Armidian Karyatama Tbk,Bahan Baku
ARTA,Arthavest Tbk,Keuangan
ARTI,Ratu Prabu Energi Tbk,Energi
ASBI,Asuransi Bintang Tbk,Keuangan
ASDM,Asuransi Dayin Mitra Tbk,Keuangan
ASGR,Astra Graphia Tbk,Perdagangan
ASJT,Asuransi Jasa Tania Tbk,Keuangan
ASMI,Astra Sedaya Finance Tbk,Keuangan
ASPI,Andalan Sakti Primaindo Tbk,Energi
ASRM,Asuransi Ramayana Tbk,Keuangan
ATAP,Trimitra Prawara Goldland Tbk,Properti
AXIO,Axio Wireless Indonesia Tbk,Teknologi
AYLS,Agro Yasa Lestari Tbk,Pertanian
BABP,Bank MNC Internasional Tbk,Keuangan
BACA,Bank Capital Indonesia Tbk,Keuangan
BALI,Bali Towerindo Sentra Tbk,Infrastruktur
BAPA,Bekasi Asri Pemula Tbk,Properti
BAPI,Bhakti Agung Propertindo Tbk,Properti
BATA,Sepatu Bata Tbk,Perindustrian
BAUT,Mitra Angkasa Sejahtera Tbk,Perdagangan
BAYU,Bayu Buana Tbk,Perdagangan
BBHI,Allo Bank Indonesia Tbk,Keuangan
BBKP,Bank KB Bukopin Tbk,Keuangan
BBLD,Buana Finance Tbk,Keuangan
BBMD,Bank Mestika Dharma Tbk,Keuangan
BBSI,Bumi Benowo Sukses Sejahtera Tbk,Properti
BBSS,Bumi Benowo Steel Tbk,Bahan Baku
BCAP,MNC Kapital Indonesia Tbk,Keuangan
BCIC,Bank JTrust Indonesia Tbk,Keuangan
BCIP,Bumi Citra Permai Tbk,Properti
BEEF,Estika Tata Tiara Tbk,Konsumer
BEKS,Bank Pembangunan Daerah Banten Tbk,Keuangan
BELL,Trisula Textile Industries Tbk,Perindustrian
BESS,Batulicin Nusantara Maritim Tbk,Transportasi
BGTG,Bank Ganesha Tbk,Keuangan
BHAT,Bharat Express Tbk,Transportasi
BHIT,MNC Asia Holding Tbk,Keuangan
BIKA,Binakarya Jaya Abadi Tbk,Properti
BIKE,Sepeda Bersama Indonesia Tbk,Transportasi
BIMA,Primarindo Asia Infrastructure Tbk,Perindustrian
BINA,Bank Ina Perdana Tbk,Keuangan
BIPI,Astrindo Nusantara Infrastruktur Tbk,Energi
BISI,Bisi International Tbk,Pertanian
BKDP,Bukit Darmo Property Tbk,Properti
BKSL,Sentul City Tbk,Properti
BKSW,Bank QNB Indonesia Tbk,Keuangan
BLTZ,Graha Layar Prima Tbk,Media
BLUE,Berkah Beton Sadaya Tbk,Bahan Baku
BMAS,Bank Maspion Indonesia Tbk,Keuangan
BMHS,Bundamedik Tbk,Kesehatan
BMSR,Bintang Mitra Semestaraya Tbk,Perdagangan
BMTR,Global Mediacom Tbk,Media
BNBA,Bank Bumi Arta Tbk,Keuangan
BNBR,Bakrie & Brothers Tbk,Perindustrian
BNLI,Bank Permata Tbk,Keuangan
BNPC,Seko Sea Food Tbk,Pertanian
BOBA,Formosa Ingredient Factory Tbk,Konsumer
BOGA,Bintang Oto Global Tbk,Perindustrian
BOLA,Bali Bintang Sejahtera Tbk,Hotel
BOLT,Garuda Metalindo Tbk,Perindustrian
BOSS,Borneo Olah Sarana Sukses Tbk,Energi
BPFI,Batavia Prosperindo Finance Tbk,Keuangan
BPII,Batavia Prosperindo Internasional Tbk,Keuangan
BRAM,Indo Kordsa Tbk,Perindustrian
BRNA,Berlina Tbk,Bahan Baku
BSML,Bintang Samudera Mandiri Lines Tbk,Transportasi
BTEK,Bumi Teknokultura Unggul Tbk,Pertanian
BTON,Betonjaya Manunggal Tbk,Bahan Baku
BTPS,Bank BTPN Syariah Tbk,Keuangan
BUDI,Budi Starch & Sweetener Tbk,Konsumer
BUKK,Bukaka Teknik Utama Tbk,Infrastruktur
BVIC,Bank Victoria International Tbk,Keuangan
BYAN,Bayan Resources Tbk,Energi
BYSP,Temas Tbk,Transportasi
CAKK,Cahayaputra Asa Keramik Tbk,Bahan Baku
CANI,Capitol Nusantara Indonesia Tbk,Transportasi
CARE,Graha Prima Mentari Tbk,Konsumer
CARS,Industri dan Perdagangan Bintraco Dharma Tbk,Perdagangan
CASA,Capital Financial Indonesia Tbk,Keuangan
CBMF,Cahaya Benteng Mas Tbk,Bahan Baku
CBPE,Cisarua Mountain Dairy Tbk,Konsumer
CCSI,Communication Cable Systems Indonesia Tbk,Infrastruktur
CENT,Centratama Telekomunikasi Indonesia Tbk,Infrastruktur
CGAS,Citra Tubindo Tbk,Bahan Baku
CHEM,Chemicalnusa Industry Tbk,Bahan Baku
CHIP,Pelita Teknologi Global Tbk,Teknologi
CINT,Chitose Internasional Tbk,Perindustrian
CITA,Cita Mineral Investindo Tbk,Bahan Baku
CLAY,Citra Putra Realty Tbk,Properti
CLPI,Colorpak Indonesia Tbk,Bahan Baku
CMRY,Cisarua Mountain Dairy Tbk,Konsumer
CNKO,Exploitasi Energi Indonesia Tbk,Energi
CNMA,Cinema Kita Tbk,Media
CNTX,Century Textile Industry Tbk,Perindustrian
COAL,Black Diamond Resources Tbk,Energi
COCO,Wahana Interfood Nusantara Tbk,Konsumer
COGS,B&G Foods Indonesia Tbk,Konsumer
COKE,Coca Cola Europacific Partners Indonesia Tbk,Konsumer
COOL,Kino Indonesia Tbk,Konsumer
CPGT,Argo Citra Graha Tbk,Properti
CPRI,Capri Nusa Sealand Tbk,Transportasi
CPRO,Central Proteina Prima Tbk,Pertanian
CSMI,Indonesia Pondasi Raya Tbk,Infrastruktur
CSRA,Cisadane Sawit Raya Tbk,Pertanian
DADA,Diamond Citra Propertindo Tbk,Properti
DAYA,Duta Intidaya Tbk,Perdagangan
DEFI,Danasupra Erapacific Tbk,Keuangan
DELF,Dewata Freight International Tbk,Transportasi
DEWA,Darma Henwa Tbk,Energi
DFAM,Dafam Property Indonesia Tbk,Hotel
DGNS,Diagnos Laboratorium Utama Tbk,Kesehatan
DIGI,Arkadia Digital Media Tbk,Teknologi
DKFT,Central Omega Resources Tbk,Bahan Baku
DMMX,Digital Mediatama Maxima Tbk,Teknologi
DNAR,Bank Oke Indonesia Tbk,Keuangan
DPNS,Duta Pertiwi Nusantara Tbk,Bahan Baku
DRMA,Dharma Polimetal Tbk,Perindustrian
DSFI,Dharma Samudera Fishing Industries Tbk,Pertanian
DSSA,Dian Swastatika Sentosa Tbk,Energi
DUTI,Duta Pertiwi Tbk,Properti
DWGL,Dwi Guna Laksana Tbk,Energi
ELTY,Bakrieland Development Tbk,Properti
ENAK,Sari Kreasi Boga Tbk,Konsumer
EMDE,Megapolitan Developments Tbk,Properti
ENRG,Energi Mega Persada Tbk,Energi
ENZO,Morenzo Abadi Perkasa Tbk,Perdagangan
EPAC,PT Ecopolindo Investama Tbk,Bahan Baku
ERTX,Eratex Djaja Tbk,Perindustrian
ESIP,Sinergi Inti Plastindo Tbk,Bahan Baku
ESSA,Surya Esa Perkasa Tbk,Energi
ESTI,Ever Shine Tex Tbk,Perindustrian
ETWA,Eterindo Wahanatama Tbk,Bahan Baku
FAPA,Far Pacific Prima Tbk,Perdagangan
FIRE,Alfa Energi Investama Tbk,Energi
FISH,FKS Multi Agro Tbk,Pertanian
FITT,Hotel Fitra International Tbk,Hotel
FIMP,Fimperkasa Utama Tbk,Transportasi
FLMC,Falmaco Nonwoven Industri Tbk,Perindustrian
FMII,Fortune Mate Indonesia Tbk,Properti
FOOD,Sentra Food Indonesia Tbk,Konsumer
FORU,Fortune Indonesia Tbk,Perdagangan
FPNI,Lotte Chemical Titan Tbk,Bahan Baku
FREN,Smartfren Telecom Tbk,Infrastruktur
FUJI,Fuji Finance Indonesia Tbk,Keuangan
FUTR,Future Data Tech Tbk,Teknologi
GAMA,Gading Development Tbk,Properti
GDST,Gunawan Dianjaya Steel Tbk,Bahan Baku
GDYR,Goodyear Indonesia Tbk,Perindustrian
GEMA,Gema Grahasarana Tbk,Perdagangan
GGRP,Gunung Raja Paksi Tbk,Bahan Baku
GLOB,Globe Kita Terang Tbk,Konsumer
GLVA,Galva Technologies Tbk,Perindustrian
GMFI,Garuda Maintenance Facility Aero Asia Tbk,Transportasi
GMTD,Gowa Makassar Tourism Development Tbk,Properti
GOLL,Golden Plantation Tbk,Pertanian
GPSO,Geoprima Solusi Tbk,Teknologi
GRIA,Cahaya Bintang Medan Tbk,Properti
GSMF,Equity Development Investment Tbk,Keuangan
GTBO,Garda Tujuh Buana Tbk,Energi
GTSI,GTS Internasional Tbk,Transportasi
GWSA,Greenwood Sejahtera Tbk,Properti
GZCO,Gozco Plantations Tbk,Pertanian
HADE,Himalaya Energi Perkasa Tbk,Energi
HAIS,Hakaaston Tbk,Perindustrian
HDFA,HD Finance Tbk,Keuangan
HDIT,Hensel Davest Indonesia Tbk,Perdagangan
HDTX,Panasia Indo Resources Tbk,Perindustrian
HITS,Humpuss Intermoda Transportasi Tbk,Transportasi
HKMU,HK Metals Utama Tbk,Bahan Baku
HOKI,Buyung Poetra Sembada Tbk,Konsumer
HOME,Hotel Mandarine Regency Tbk,Hotel
HOPE,Harapan Duta Pertiwi Tbk,Properti
HRME,Menthobi Makmur Lestari Tbk,Konsumer
IATA,Indonesia Air Transport Tbk,Transportasi
IBFN,Intan Baruprana Finance Tbk,Keuangan
IBOS,Integrasi B2B Ekosistem Tbk,Teknologi
IBST,Inti Bangun Sejahtera Tbk,Infrastruktur
ICON,Island Concepts Indonesia Tbk,Hotel
IDEA,Idea Indonesia Akademi Tbk,Konsumer
IFII,Indonesia Fibreboard Industry Tbk,Bahan Baku
IFSH,Ifishdeco Tbk,Konsumer
IGAR,Champion Pacific Indonesia Tbk,Bahan Baku
IIKP,Inti Agri Resources Tbk,Pertanian
IKAI,Intikeramik Alamasri Industri Tbk,Bahan Baku
IKBI,Sumi Indo Kabel Tbk,Perindustrian
IMJS,Indomobil Multi Jasa Tbk,Transportasi
IMPC,Impack Pratama Industri Tbk,Bahan Baku
INAI,Indal Aluminium Industry Tbk,Bahan Baku
INCF,Indo Komoditi Korpora Tbk,Keuangan
INCI,Intanwijaya Internasional Tbk,Bahan Baku
INDR,Indo-Rama Synthetics Tbk,Perindustrian
INDX,Tanah Laut Tbk,Perdagangan
INDY,Indika Energy Tbk,Energi
INOV,Inocycle Technology Group Tbk,Bahan Baku
INPC,Bank Artha Graha Internasional Tbk,Keuangan
INPP,Indonesian Paradise Property Tbk,Properti
INPS,Indah Prakasa Sentosa Tbk,Perdagangan
INRU,Toba Pulp Lestari Tbk,Bahan Baku
INTA,Intraco Penta Tbk,Perdagangan
INTD,Inter Delta Tbk,Perdagangan
IPAC,Era Mandiri Cemerlang Tbk,Properti
IPCC,Indonesia Kendaraan Terminal Tbk,Infrastruktur
IPCM,Jasa Armada Indonesia Tbk,Transportasi
IPOL,Indopoly Swakarsa Industry Tbk,Bahan Baku
IPPE,Indo Pureco Pratama Tbk,Konsumer
IPTV,MNC Vision Networks Tbk,Media
IRRA,Itama Ranoraya Tbk,Perdagangan
IRSX,Indonesia Ruipu Nickel And Chrome Alloy Tbk,Bahan Baku
ISSP,Steel Pipe Industry of Indonesia Tbk,Bahan Baku
ITIC,Indonesian Tobacco Tbk,Konsumer
ITMA,Sumber Energi Andalan Tbk,Energi
JADI,Jadi Abadi Corak Biscuit Tbk,Konsumer
JARR,Jhonlin Agro Raya Tbk,Pertanian
JAST,Jasnita Telekomindo Tbk,Infrastruktur
JAWA,Jaya Agra Wattie Tbk,Pertanian
JAYA,Armada Berjaya Trans Tbk,Transportasi
JAZZ,Graha Andrasenta Propertindo Tbk,Properti
JFPA,Japfa Comfeed Tbk,Pertanian
JHID,Jardin Internasional Tbk,Transportasi
JKON,Jaya Konstruksi Manggala Pratama Tbk,Infrastruktur
JKSW,Jakarta Setiabudi Internasional Tbk,Properti
JMAS,Asuransi Jiwa Syariah Jasa Mitra Abadi Tbk,Keuangan
JPRS,Jaya Pari Steel Tbk,Bahan Baku
JSKY,Sky Energy Indonesia Tbk,Energi
JTPE,Jasuindo Tiga Perkasa Tbk,Perindustrian
KARW,ICTSI Jasa Prima Tbk,Infrastruktur
KBAG,Karyadibya Mahardhika Tbk,Konsumer
KBLV,First Media Tbk,Media
KBRI,Kertas Basuki Rachmat Indonesia Tbk,Bahan Baku
KDSI,Kedawung Setia Industrial Tbk,Perindustrian
KEEN,Kencana Energi Lestari Tbk,Energi
KEJU,Mulia Boga Raya Tbk,Konsumer
KIAS,Keramika Indonesia Assosiasi Tbk,Bahan Baku
KICI,Kedaung Indah Can Tbk,Perindustrian
KIOS,Kioson Komersial Indonesia Tbk,Perdagangan
KJEN,Krida Jaringan Nusantara Tbk,Transportasi
KMDS,Kurniamitra Duta Sentosa Tbk,Konsumer
KMTR,Kirana Megatara Tbk,Bahan Baku
KOBX,Kobexindo Tractors Tbk,Perindustrian
KOIN,Kokoh Inti Arebama Tbk,Perdagangan
KONI,Perdana Bangun Pusaka Tbk,Perindustrian
KOPI,Mitra Boga Ventura Tbk,Konsumer
KPAL,Steadfast Marine Tbk,Transportasi
KPAS,Cottonindo Ariesta Tbk,Perindustrian
KPIG,MNC Land Tbk,Properti
KRAS,Krakatau Steel Tbk,Bahan Baku
KREN,Kresna Graha Investama Tbk,Keuangan
KUAS,Ace Oldfields Tbk,Perindustrian
LABA,Ladangbaja Murni Tbk,Bahan Baku
LAND,Trimitra Propertindo Tbk,Properti
LAPD,Leyand International Tbk,Energi
LCKM,LCK Global Kedaton Tbk,Konsumer
LEAD,Logindo Samudramakmur Tbk,Transportasi
LIFE,Asuransi Jiwa Sinarmas MSIG Tbk,Keuangan
LION,Lion Metal Works Tbk,Bahan Baku
LMAS,Limas Indonesia Makmur Tbk,Perdagangan
LMPI,Langgeng Makmur Industri Tbk,Perindustrian
LMSH,Lionmesh Prima Tbk,Bahan Baku
LPCK,Lippo Cikarang Tbk,Properti
LPGI,Lippo General Insurance Tbk,Keuangan
LPPS,Lenox Pasifik Investama Tbk,Properti
LRNA,Eka Sari Lorena Transport Tbk,Transportasi
LTLS,Lautan Luas Tbk,Perdagangan
LUCK,Sentral Mitra Informatika Tbk,Teknologi
LUCY,Lima Dua Lima Tiga Tbk,Konsumer
MABA,Marga Abhinaya Abadi Tbk,Infrastruktur
MAHA,Maha Industri Coal Tbk,Energi
MAMI,Mas Murni Indonesia Tbk,Properti
MANG,Emdeki Utama Tbk,Bahan Baku
MAPA,MAP Aktif Adiperkasa Tbk,Perdagangan
MAPB,MAP Boga Adiperkasa Tbk,Perdagangan
MARK,Mark Dynamics Indonesia Tbk,Perindustrian
MASA,Multistrada Arah Sarana Tbk,Perindustrian
MAYA,Bank Mayapada Internasional Tbk,Keuangan
MBMA,Mitra Bumi Mining and Trading Tbk,Bahan Baku
MBSS,Mitrabahtera Segara Sejati Tbk,Transportasi
MBTO,Martina Berto Tbk,Konsumer
MCAS,M Cash Integrasi Tbk,Perdagangan
MCOL,Prima Andalan Mandiri Tbk,Teknologi
MDIA,Intermedia Capital Tbk,Media
MDKI,Eratex Djaja Tbk,Perindustrian
MDLN,Modernland Realty Tbk,Properti
MDRN,Modern Internasional Tbk,Perdagangan
MENN,Menn Teknologi Indonesia Tbk,Teknologi
MGNA,Magna Investama Mandiri Tbk,Keuangan
MGRO,Mahkota Group Tbk,Konsumer
MICE,Multi Indocitra Tbk,Perdagangan
MIDI,Midi Utama Indonesia Tbk,Perdagangan
MINA,Sanurhasta Mitra Tbk,Pertanian
MIRA,Mitra International Resources Tbk,Transportasi
MITI,Mitra Investindo Tbk,Perdagangan
MKAP,Multi Capital Indonesia Tbk,Keuangan
MKNT,Mitra Komunikasi Nusantara Tbk,Perdagangan
MLIA,Mulia Industrindo Tbk,Bahan Baku
MLPL,Multipolar Tbk,Perdagangan
MMLP,Mega Manunggal Property Tbk,Properti
MOLI,Madusari Murni Indah Tbk,Bahan Baku
MPOW,Megapower Makmur Tbk,Energi
MPPA,Matahari Putra Prima Tbk,Perdagangan
MPRO,Medco Power Indonesia Tbk,Energi
MRAT,Mustika Ratu Tbk,Konsumer
MREI,Maskapai Reasuransi Indonesia Tbk,Keuangan
MSIN,MNC Studios International Tbk,Media
MSKY,MNC Sky Vision Tbk,Media
MTFN,Capitalinc Investment Tbk,Keuangan
MTMH,Murni Sadar Tbk,Properti
MTPS,Meta Epsi Tbk,Perindustrian
MTRA,Mitra Pemuda Tbk,Infrastruktur
MTWI,Malacca Trust Wuwungan Insurance Tbk,Keuangan
"""


def parse_and_add():
    """Parse and add stocks to database"""
    with app.app_context():
        stocks = []
        for line in FINAL_STOCKS.strip().split('\n'):
            if line.strip():
                parts = line.strip().split(',')
                if len(parts) >= 3:
                    stocks.append({
                        'symbol': parts[0].strip(),
                        'name': parts[1].strip(),
                        'sector': parts[2].strip()
                    })
        
        print(f"Stocks in this batch: {len(stocks)}")
        
        # Get existing symbols
        existing = {s.symbol for s in Stock.query.all()}
        print(f"Existing stocks in database: {len(existing)}")
        
        # Add new stocks
        added = 0
        for stock_data in stocks:
            if stock_data['symbol'] not in existing:
                stock = Stock(
                    symbol=stock_data['symbol'],
                    name=stock_data['name'],
                    sector=stock_data.get('sector', 'Lainnya'),
                    is_active=True
                )
                db.session.add(stock)
                added += 1
                existing.add(stock_data['symbol'])
        
        db.session.commit()
        
        total = Stock.query.count()
        print(f"\n✅ Database updated!")
        print(f"   - Added: {added} new stocks")
        print(f"   - Total stocks now: {total}")


if __name__ == '__main__':
    parse_and_add()
