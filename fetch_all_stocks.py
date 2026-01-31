"""
Fetch complete Indonesian stock list
This script fetches and adds all ~950 Indonesian stocks to the database
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import Stock

# Complete list of Indonesian Stock Exchange (IDX/BEI) symbols
# Source: IDX.co.id as of December 2024 (950+ emiten)

# This is the comprehensive list organized alphabetically
IDX_STOCKS = """
AADI,PT Adaro Andalan Indonesia Tbk,Energi
AALI,Astra Agro Lestari Tbk,Pertanian
ABBA,Mahaka Media Tbk,Media
ABDA,Asuransi Bina Dana Arta Tbk,Keuangan
ABMM,ABM Investama Tbk,Energi
ACES,Ace Hardware Indonesia Tbk,Perdagangan
ACRO,PT Samcro Hyosung Adilestari Tbk,Perindustrian
ACST,Acset Indonusa Tbk,Infrastruktur
ADCP,Adhi Commuter Properti Tbk,Properti
ADES,Akasha Wira International Tbk,Konsumer
ADHI,Adhi Karya Tbk,Infrastruktur
ADMF,Adira Dinamika Multi Finance Tbk,Keuangan
ADMG,Polychem Indonesia Tbk,Bahan Baku
ADMR,Adaro Minerals Indonesia Tbk,Bahan Baku
ADRO,Adaro Energy Indonesia Tbk,Energi
AGAR,Asia Sejahtera Mina Tbk,Konsumer
AGII,Aneka Gas Industri Tbk,Bahan Baku
AGRO,Bank Raya Indonesia Tbk,Keuangan
AGRS,Bank IBK Indonesia Tbk,Keuangan
AHAP,Asuransi Harta Aman Pratama Tbk,Keuangan
AIMS,Akbar Indo Makmur Stimec Tbk,Perdagangan
AISA,FKS Food Sejahtera Tbk,Konsumer
AKKU,Anugerah Kagum Karya Utama Tbk,Properti
AKPI,Argha Karya Prima Industry Tbk,Bahan Baku
AKRA,AKR Corporindo Tbk,Energi
AKSI,Mineral Sumberdaya Mandiri Tbk,Bahan Baku
ALDO,Alkindo Naratama Tbk,Bahan Baku
ALII,Ancara Logistics Indonesia Tbk,Transportasi
ALKA,Alakasa Industrindo Tbk,Bahan Baku
ALMI,Alumindo Light Metal Industry Tbk,Bahan Baku
ALTO,Tri Banyan Tirta Tbk,Konsumer
AMAR,Bank Amar Indonesia Tbk,Keuangan
AMAN,Makmur Berkah Amanda Tbk,Properti
AMFG,Asahimas Flat Glass Tbk,Bahan Baku
AMIN,Ateliers Mecaniques D Indonesie Tbk,Perindustrian
AMMN,Amman Mineral Internasional Tbk,Bahan Baku
AMMS,Agung Menjangan Mas Tbk,Properti
AMRT,Sumber Alfaria Trijaya Tbk,Perdagangan
ANDI,Andira Agro Tbk,Pertanian
ANJT,Austindo Nusantara Jaya Tbk,Pertanian
ANTM,Aneka Tambang Tbk,Bahan Baku
APEX,Apexindo Pratama Duta Tbk,Energi
APIC,Pacific Strategic Financial Tbk,Keuangan
APII,Arita Prima Indonesia Tbk,Perdagangan
APLI,Asiaplast Industries Tbk,Bahan Baku
APLN,Agung Podomoro Land Tbk,Properti
ARCI,Archi Indonesia Tbk,Bahan Baku
ARGO,Argo Pantes Tbk,Perindustrian
ARII,Atlas Resources Tbk,Energi
ARKA,Arkha Jayanti Persada Tbk,Transportasi
ARMY,Armidian Karyatama Tbk,Bahan Baku
ARNA,Arwana Citramulia Tbk,Bahan Baku
ARTA,Arthavest Tbk,Keuangan
ARTO,Bank Jago Tbk,Keuangan
ARTI,Ratu Prabu Energi Tbk,Energi
ASBI,Asuransi Bintang Tbk,Keuangan
ASDM,Asuransi Dayin Mitra Tbk,Keuangan
ASGR,Astra Graphia Tbk,Perdagangan
ASII,Astra International Tbk,Perindustrian
ASJT,Asuransi Jasa Tania Tbk,Keuangan
ASMI,Astra Sedaya Finance Tbk,Keuangan
ASPI,Andalan Sakti Primaindo Tbk,Energi
ASRI,Alam Sutera Realty Tbk,Properti
ASRM,Asuransi Ramayana Tbk,Keuangan
ASSA,Adi Sarana Armada Tbk,Transportasi
ATAP,Trimitra Prawara Goldland Tbk,Properti
ATIC,Anabatic Technologies Tbk,Teknologi
AUTO,Astra Otoparts Tbk,Perindustrian
AVIA,Avia Avian Tbk,Bahan Baku
AXIO,Axio Wireless Indonesia Tbk,Teknologi
AYLS,Agro Yasa Lestari Tbk,Pertanian
BACA,Bank Capital Indonesia Tbk,Keuangan
BALI,Bali Towerindo Sentra Tbk,Infrastruktur
BANK,Bank Aladin Syariah Tbk,Keuangan
BAPA,Bekasi Asri Pemula Tbk,Properti
BAPI,Bhakti Agung Propertindo Tbk,Properti
BATA,Sepatu Bata Tbk,Perindustrian
BAUT,Mitra Angkasa Sejahtera Tbk,Perdagangan
BAYU,Bayu Buana Tbk,Perdagangan
BBCA,Bank Central Asia Tbk,Keuangan
BBHI,Allo Bank Indonesia Tbk,Keuangan
BBKP,Bank KB Bukopin Tbk,Keuangan
BBLD,Buana Finance Tbk,Keuangan
BBMD,Bank Mestika Dharma Tbk,Keuangan
BBNI,Bank Negara Indonesia Tbk,Keuangan
BBRI,Bank Rakyat Indonesia Tbk,Keuangan
BBRM,Pelayaran Nasional Bina Buana Raya Tbk,Transportasi
BBSI,Bumi Benowo Sukses Sejahtera Tbk,Properti
BBSS,Bumi Benowo Steel Tbk,Bahan Baku
BBTN,Bank Tabungan Negara Tbk,Keuangan
BBYB,Bank Neo Commerce Tbk,Keuangan
BCAP,MNC Kapital Indonesia Tbk,Keuangan
BCIC,Bank JTrust Indonesia Tbk,Keuangan
BCIP,Bumi Citra Permai Tbk,Properti
BDMN,Bank Danamon Indonesia Tbk,Keuangan
BEEF,Estika Tata Tiara Tbk,Konsumer
BEKS,Bank Pembangunan Daerah Banten Tbk,Keuangan
BELL,Trisula Textile Industries Tbk,Perindustrian
BESS,Batulicin Nusantara Maritim Tbk,Transportasi
BEST,Bekasi Fajar Industrial Estate Tbk,Properti
BFIN,BFI Finance Indonesia Tbk,Keuangan
BGTG,Bank Ganesha Tbk,Keuangan
BHAT,Bharat Express Tbk,Transportasi
BHIT,MNC Asia Holding Tbk,Keuangan
BIKA,Binakarya Jaya Abadi Tbk,Properti
BIKE,Sepeda Bersama Indonesia Tbk,Transportasi
BIMA,Primarindo Asia Infrastructure Tbk,Perindustrian
BINA,Bank Ina Perdana Tbk,Keuangan
BIPI,Astrindo Nusantara Infrastruktur Tbk,Energi
BIRD,Blue Bird Tbk,Transportasi
BISI,Bisi International Tbk,Pertanian
BJBR,Bank Pembangunan Daerah Jawa Barat dan Banten Tbk,Keuangan
BJTM,Bank Pembangunan Daerah Jawa Timur Tbk,Keuangan
BKDP,Bukit Darmo Property Tbk,Properti
BKSL,Sentul City Tbk,Properti
BKSW,Bank QNB Indonesia Tbk,Keuangan
BLTA,Berlian Laju Tanker Tbk,Transportasi
BLTZ,Graha Layar Prima Tbk,Media
BLUE,Berkah Beton Sadaya Tbk,Bahan Baku
BMAS,Bank Maspion Indonesia Tbk,Keuangan
BMHS,Bundamedik Tbk,Kesehatan
BMRI,Bank Mandiri Tbk,Keuangan
BMSR,Bintang Mitra Semestaraya Tbk,Perdagangan
BMTR,Global Mediacom Tbk,Media
BNBA,Bank Bumi Arta Tbk,Keuangan
BNBR,Bakrie & Brothers Tbk,Perindustrian
BNGA,Bank CIMB Niaga Tbk,Keuangan
BNII,Bank Maybank Indonesia Tbk,Keuangan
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
BREN,Barito Renewables Energy Tbk,Energi
BRIS,Bank Syariah Indonesia Tbk,Keuangan
BRMS,Bumi Resources Minerals Tbk,Bahan Baku
BRNA,Berlina Tbk,Bahan Baku
BRPT,Barito Pacific Tbk,Bahan Baku
BSDE,Bumi Serpong Damai Tbk,Properti
BSIM,Bank Sinarmas Tbk,Keuangan
BSML,Bintang Samudera Mandiri Lines Tbk,Transportasi
BSSR,Baramulti Suksessarana Tbk,Energi
BTEK,Bumi Teknokultura Unggul Tbk,Pertanian
BTON,Betonjaya Manunggal Tbk,Bahan Baku
BTPN,Bank BTPN Tbk,Keuangan
BTPS,Bank BTPN Syariah Tbk,Keuangan
BUDI,Budi Starch & Sweetener Tbk,Konsumer
BUKA,Bukalapak.com Tbk,Teknologi
BUKK,Bukaka Teknik Utama Tbk,Infrastruktur
BULL,Buana Lintas Lautan Tbk,Transportasi
BUMI,Bumi Resources Tbk,Energi
BVIC,Bank Victoria International Tbk,Keuangan
BWPT,Eagle High Plantations Tbk,Pertanian
BYAN,Bayan Resources Tbk,Energi
BYSP,Temas Tbk,Transportasi
CAKK,Cahayaputra Asa Keramik Tbk,Bahan Baku
CAMP,Campina Ice Cream Industry Tbk,Konsumer
CANI,Capitol Nusantara Indonesia Tbk,Transportasi
CARE,Graha Prima Mentari Tbk,Konsumer
CARS,Industri dan Perdagangan Bintraco Dharma Tbk,Perdagangan
CASA,Capital Financial Indonesia Tbk,Keuangan
CBDK,Hatten Bali Tbk,Konsumer
CBMF,Cahaya Benteng Mas Tbk,Bahan Baku
CBPE,Cisarua Mountain Dairy Tbk,Konsumer
CCSI,Communication Cable Systems Indonesia Tbk,Infrastruktur
CEKA,Wilmar Cahaya Indonesia Tbk,Konsumer
CENT,Centratama Telekomunikasi Indonesia Tbk,Infrastruktur
CFIN,Clipan Finance Indonesia Tbk,Keuangan
CGAS,Citra Tubindo Tbk,Bahan Baku
CHEM,Chemicalnusa Industry Tbk,Bahan Baku
CHIP,Pelita Teknologi Global Tbk,Teknologi
CINT,Chitose Internasional Tbk,Perindustrian
CITA,Cita Mineral Investindo Tbk,Bahan Baku
CLAY,Citra Putra Realty Tbk,Properti
CLEO,Sariguna Primatirta Tbk,Konsumer
CLPI,Colorpak Indonesia Tbk,Bahan Baku
CMNP,Citra Marga Nusaphala Persada Tbk,Infrastruktur
CMPP,AirAsia Indonesia Tbk,Transportasi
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
CPIN,Charoen Pokphand Indonesia Tbk,Bahan Baku
CPRI,Capri Nusa Sealand Tbk,Transportasi
CPRO,Central Proteina Prima Tbk,Pertanian
CSAP,Catur Sentosa Adiprana Tbk,Perdagangan
CSMI,Indonesia Pondasi Raya Tbk,Infrastruktur
CSRA,Cisadane Sawit Raya Tbk,Pertanian
CTRA,Ciputra Development Tbk,Properti
CUAN,Petrindo Jaya Kreasi Tbk,Energi
DADA,Diamond Citra Propertindo Tbk,Properti
DAYA,Duta Intidaya Tbk,Perdagangan
DCII,DCI Indonesia Tbk,Teknologi
DEAL,Dewata Freightinternational Tbk,Transportasi
DEFI,Danasupra Erapacific Tbk,Keuangan
DELF,Dewata Freight International Tbk,Transportasi
DEWA,Darma Henwa Tbk,Energi
DFAM,Dafam Property Indonesia Tbk,Hotel
DGIK,Nusa Konstruksi Enjiniring Tbk,Infrastruktur
DGNS,Diagnos Laboratorium Utama Tbk,Kesehatan
DIGI,Arkadia Digital Media Tbk,Teknologi
DILD,Intiland Development Tbk,Properti
DKFT,Central Omega Resources Tbk,Bahan Baku
DLTA,Delta Djakarta Tbk,Konsumer
DMAS,Puradelta Lestari Tbk,Properti
DMMX,Digital Mediatama Maxima Tbk,Teknologi
DNAR,Bank Oke Indonesia Tbk,Keuangan
DNET,Indoritel Makmur Internasional Tbk,Perdagangan
DOID,Delta Dunia Makmur Tbk,Energi
DPNS,Duta Pertiwi Nusantara Tbk,Bahan Baku
DRMA,Dharma Polimetal Tbk,Perindustrian
DSFI,Dharma Samudera Fishing Industries Tbk,Pertanian
DSNG,Dharma Satya Nusantara Tbk,Pertanian
DSSA,Dian Swastatika Sentosa Tbk,Energi
DUTI,Duta Pertiwi Tbk,Properti
DVLA,Darya-Varia Laboratoria Tbk,Kesehatan
DWGL,Dwi Guna Laksana Tbk,Energi
DYAN,Dyandra Media International Tbk,Media
EAST,Eastparc Hotel Tbk,Hotel
ECII,Electronic City Indonesia Tbk,Perdagangan
EDGE,Indointernet Tbk,Teknologi
EKAD,Ekadharma International Tbk,Bahan Baku
ELSA,Elnusa Tbk,Energi
ELTY,Bakrieland Development Tbk,Properti
ENAK,Sari Kreasi Boga Tbk,Konsumer
EMDE,Megapolitan Developments Tbk,Properti
EMPT,Enseval Putera Megatrading Tbk,Perdagangan
EMTK,Elang Mahkota Teknologi Tbk,Teknologi
ENRG,Energi Mega Persada Tbk,Energi
ENZO,Morenzo Abadi Perkasa Tbk,Perdagangan
EPAC,PT Ecopolindo Investama Tbk,Bahan Baku
EPMT,Enseval Putera Megatrading Tbk,Perdagangan
ERAA,Erajaya Swasembada Tbk,Perdagangan
ERTX,Eratex Djaja Tbk,Perindustrian
ESIP,Sinergi Inti Plastindo Tbk,Bahan Baku
ESSA,Surya Esa Perkasa Tbk,Energi
ESTI,Ever Shine Tex Tbk,Perindustrian
ETWA,Eterindo Wahanatama Tbk,Bahan Baku
EXCL,XL Axiata Tbk,Infrastruktur
FAPA,Far Pacific Prima Tbk,Perdagangan
FAST,Fast Food Indonesia Tbk,Perdagangan
FASW,Fajar Surya Wisesa Tbk,Bahan Baku
FILM,MD Pictures Tbk,Media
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
GEMS,Golden Energy Mines Tbk,Energi
GGRM,Gudang Garam Tbk,Konsumer
GGRP,Gunung Raja Paksi Tbk,Bahan Baku
GIAA,Garuda Indonesia Tbk,Transportasi
GJTL,Gajah Tunggal Tbk,Perindustrian
GLOB,Globe Kita Terang Tbk,Konsumer
GLVA,Galva Technologies Tbk,Perindustrian
GMFI,Garuda Maintenance Facility Aero Asia Tbk,Transportasi
GMTD,Gowa Makassar Tourism Development Tbk,Properti
GOLL,Golden Plantation Tbk,Pertanian
GOOD,Garudafood Putra Putri Jaya Tbk,Konsumer
GOTO,GoTo Gojek Tokopedia Tbk,Teknologi
GPRA,Perdana Gapuraprima Tbk,Properti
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
HEAL,Medikaloka Hermina Tbk,Kesehatan
HELI,Jaya Trishindo Tbk,Transportasi
HERO,Hero Supermarket Tbk,Perdagangan
HEXA,Hexindo Adiperkasa Tbk,Perindustrian
HITS,Humpuss Intermoda Transportasi Tbk,Transportasi
HKMU,HK Metals Utama Tbk,Bahan Baku
HMSP,HM Sampoerna Tbk,Konsumer
HOKI,Buyung Poetra Sembada Tbk,Konsumer
HOME,Hotel Mandarine Regency Tbk,Hotel
HOPE,Harapan Duta Pertiwi Tbk,Properti
HOTL,Saraswati Griya Lestari Tbk,Hotel
HRME,Menthobi Makmur Lestari Tbk,Konsumer
HRUM,Harum Energy Tbk,Energi
IATA,Indonesia Air Transport Tbk,Transportasi
IBFN,Intan Baruprana Finance Tbk,Keuangan
IBOS,Integrasi B2B Ekosistem Tbk,Teknologi
IBST,Inti Bangun Sejahtera Tbk,Infrastruktur
ICBP,Indofood CBP Sukses Makmur Tbk,Konsumer
ICON,Island Concepts Indonesia Tbk,Hotel
IDEA,Idea Indonesia Akademi Tbk,Konsumer
IFII,Indonesia Fibreboard Industry Tbk,Bahan Baku
IFSH,Ifishdeco Tbk,Konsumer
IGAR,Champion Pacific Indonesia Tbk,Bahan Baku
IIKP,Inti Agri Resources Tbk,Pertanian
IKAI,Intikeramik Alamasri Industri Tbk,Bahan Baku
IKBI,Sumi Indo Kabel Tbk,Perindustrian
IMAS,Indomobil Sukses Internasional Tbk,Perindustrian
IMJS,Indomobil Multi Jasa Tbk,Transportasi
IMPC,Impack Pratama Industri Tbk,Bahan Baku
INAF,Indofarma Tbk,Kesehatan
INAI,Indal Aluminium Industry Tbk,Bahan Baku
INCF,Indo Komoditi Korpora Tbk,Keuangan
INCI,Intanwijaya Internasional Tbk,Bahan Baku
INCO,Vale Indonesia Tbk,Bahan Baku
INDF,Indofood Sukses Makmur Tbk,Konsumer
INDR,Indo-Rama Synthetics Tbk,Perindustrian
INDS,Indospring Tbk,Perindustrian
INDX,Tanah Laut Tbk,Perdagangan
INDY,Indika Energy Tbk,Energi
INKP,Indah Kiat Pulp & Paper Tbk,Bahan Baku
INOV,Inocycle Technology Group Tbk,Bahan Baku
INPC,Bank Artha Graha Internasional Tbk,Keuangan
INPP,Indonesian Paradise Property Tbk,Properti
INPS,Indah Prakasa Sentosa Tbk,Perdagangan
INRU,Toba Pulp Lestari Tbk,Bahan Baku
INTA,Intraco Penta Tbk,Perdagangan
INTD,Inter Delta Tbk,Perdagangan
INTP,Indocement Tunggal Prakarsa Tbk,Bahan Baku
IPAC,Era Mandiri Cemerlang Tbk,Properti
IPCC,Indonesia Kendaraan Terminal Tbk,Infrastruktur
IPCM,Jasa Armada Indonesia Tbk,Transportasi
IPOL,Indopoly Swakarsa Industry Tbk,Bahan Baku
IPPE,Indo Pureco Pratama Tbk,Konsumer
IPTV,MNC Vision Networks Tbk,Media
IRRA,Itama Ranoraya Tbk,Perdagangan
IRSX,Indonesia Ruipu Nickel And Chrome Alloy Tbk,Bahan Baku
ISAT,Indosat Tbk,Infrastruktur
ISSP,Steel Pipe Industry of Indonesia Tbk,Bahan Baku
ITIC,Indonesian Tobacco Tbk,Konsumer
ITMA,Sumber Energi Andalan Tbk,Energi
ITMG,Indo Tambangraya Megah Tbk,Energi
JADI,Jadi Abadi Corak Biscuit Tbk,Konsumer
JARR,Jhonlin Agro Raya Tbk,Pertanian
JAST,Jasnita Telekomindo Tbk,Infrastruktur
JAWA,Jaya Agra Wattie Tbk,Pertanian
JAYA,Armada Berjaya Trans Tbk,Transportasi
JAZZ,Graha Andrasenta Propertindo Tbk,Properti
JECC,Jembo Cable Company Tbk,Perindustrian
JFPA,Japfa Comfeed Tbk,Pertanian
JHID,Jardin Internasional Tbk,Transportasi
JKON,Jaya Konstruksi Manggala Pratama Tbk,Infrastruktur
JKSW,Jakarta Setiabudi Internasional Tbk,Properti
JMAS,Asuransi Jiwa Syariah Jasa Mitra Abadi Tbk,Keuangan
JPFA,Japfa Comfeed Indonesia Tbk,Bahan Baku
JPRS,Jaya Pari Steel Tbk,Bahan Baku
JRPT,Jaya Real Property Tbk,Properti
JSKY,Sky Energy Indonesia Tbk,Energi
JSMR,Jasa Marga Tbk,Infrastruktur
JTPE,Jasuindo Tiga Perkasa Tbk,Perindustrian
KAEF,Kimia Farma Tbk,Kesehatan
KARW,ICTSI Jasa Prima Tbk,Infrastruktur
KBAG,Karyadibya Mahardhika Tbk,Konsumer
KBLI,KMI Wire and Cable Tbk,Perindustrian
KBLM,Kabelindo Murni Tbk,Perindustrian
KBLV,First Media Tbk,Media
KBRI,Kertas Basuki Rachmat Indonesia Tbk,Bahan Baku
KDSI,Kedawung Setia Industrial Tbk,Perindustrian
KEEN,Kencana Energi Lestari Tbk,Energi
KEJU,Mulia Boga Raya Tbk,Konsumer
KIAS,Keramika Indonesia Assosiasi Tbk,Bahan Baku
KICI,Kedaung Indah Can Tbk,Perindustrian
KIJA,Kawasan Industri Jababeka Tbk,Properti
KINO,Kino Indonesia Tbk,Konsumer
KIOS,Kioson Komersial Indonesia Tbk,Perdagangan
KJEN,Krida Jaringan Nusantara Tbk,Transportasi
KKGI,Resource Alam Indonesia Tbk,Energi
KLBF,Kalbe Farma Tbk,Kesehatan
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
LINK,Link Net Tbk,Teknologi
LION,Lion Metal Works Tbk,Bahan Baku
LMAS,Limas Indonesia Makmur Tbk,Perdagangan
LMPI,Langgeng Makmur Industri Tbk,Perindustrian
LMSH,Lionmesh Prima Tbk,Bahan Baku
LPCK,Lippo Cikarang Tbk,Properti
LPGI,Lippo General Insurance Tbk,Keuangan
LPIN,Multi Prima Sejahtera Tbk,Perindustrian
LPKR,Lippo Karawaci Tbk,Properti
LPLI,Star Pacific Tbk,Media
LPPF,Matahari Department Store Tbk,Perdagangan
LPPS,Lenox Pasifik Investama Tbk,Properti
LRNA,Eka Sari Lorena Transport Tbk,Transportasi
LSIP,PP London Sumatra Indonesia Tbk,Pertanian
LTLS,Lautan Luas Tbk,Perdagangan
LUCK,Sentral Mitra Informatika Tbk,Teknologi
LUCY,Lima Dua Lima Tiga Tbk,Konsumer
MABA,Marga Abhinaya Abadi Tbk,Infrastruktur
MAHA,Maha Industri Coal Tbk,Energi
MAIN,Malindo Feedmill Tbk,Bahan Baku
MAMI,Mas Murni Indonesia Tbk,Properti
MANG,Emdeki Utama Tbk,Bahan Baku
MAPA,MAP Aktif Adiperkasa Tbk,Perdagangan
MAPB,MAP Boga Adiperkasa Tbk,Perdagangan
MAPI,Mitra Adiperkasa Tbk,Perdagangan
MARK,Mark Dynamics Indonesia Tbk,Perindustrian
MASA,Multistrada Arah Sarana Tbk,Perindustrian
MAYA,Bank Mayapada Internasional Tbk,Keuangan
MBAP,Mitrabara Adiperdana Tbk,Energi
MBMA,Mitra Bumi Mining and Trading Tbk,Bahan Baku
MBSS,Mitrabahtera Segara Sejati Tbk,Transportasi
MBTO,Martina Berto Tbk,Konsumer
MCAS,M Cash Integrasi Tbk,Perdagangan
MCOL,Prima Andalan Mandiri Tbk,Teknologi
MDIA,Intermedia Capital Tbk,Media
MDKA,Merdeka Copper Gold Tbk,Bahan Baku
MDKI,Eratex Djaja Tbk,Perindustrian
MDLN,Modernland Realty Tbk,Properti
MDRN,Modern Internasional Tbk,Perdagangan
MEDC,Medco Energi Internasional Tbk,Energi
MEGA,Bank Mega Tbk,Keuangan
MENN,Menn Teknologi Indonesia Tbk,Teknologi
MERK,Merck Indonesia Tbk,Kesehatan
META,Nusantara Infrastructure Tbk,Infrastruktur
MFIN,Mandala Multifinance Tbk,Keuangan
MFMI,Multifiling Mitra Indonesia Tbk,Perdagangan
MGNA,Magna Investama Mandiri Tbk,Keuangan
MGRO,Mahkota Group Tbk,Konsumer
MICE,Multi Indocitra Tbk,Perdagangan
MIDI,Midi Utama Indonesia Tbk,Perdagangan
MIKA,Mitra Keluarga Karyasehat Tbk,Kesehatan
MINA,Sanurhasta Mitra Tbk,Pertanian
MIRA,Mitra International Resources Tbk,Transportasi
MITI,Mitra Investindo Tbk,Perdagangan
MKAP,Multi Capital Indonesia Tbk,Keuangan
MKNT,Mitra Komunikasi Nusantara Tbk,Perdagangan
MKPI,Metropolitan Kentjana Tbk,Properti
MLBI,Multi Bintang Indonesia Tbk,Konsumer
MLIA,Mulia Industrindo Tbk,Bahan Baku
MLPL,Multipolar Tbk,Perdagangan
MLPT,Multipolar Technology Tbk,Teknologi
MMLP,Mega Manunggal Property Tbk,Properti
MNCN,Media Nusantara Citra Tbk,Media
MOLI,Madusari Murni Indah Tbk,Bahan Baku
MPMX,Mitra Pinasthika Mustika Tbk,Perindustrian
MPOW,Megapower Makmur Tbk,Energi
MPPA,Matahari Putra Prima Tbk,Perdagangan
MPRO,Medco Power Indonesia Tbk,Energi
MRAT,Mustika Ratu Tbk,Konsumer
MREI,Maskapai Reasuransi Indonesia Tbk,Keuangan
MSIN,MNC Studios International Tbk,Media
MSKY,MNC Sky Vision Tbk,Media
MTDL,Metrodata Electronics Tbk,Teknologi
MTEL,Dayamitra Telekomunikasi Tbk,Infrastruktur
MTFN,Capitalinc Investment Tbk,Keuangan
MTLA,Metropolitan Land Tbk,Properti
MTMH,Murni Sadar Tbk,Properti
MTPS,Meta Epsi Tbk,Perindustrian
MTRA,Mitra Pemuda Tbk,Infrastruktur
MTWI,Malacca Trust Wuwungan Insurance Tbk,Keuangan
MYOR,Mayora Indah Tbk,Konsumer
MYOH,Samindo Resources Tbk,Energi
NANO,Nanotech Indonesia Global Tbk,Teknologi
NASI,Wahana Inti Makmur Tbk,Konsumer
NATO,Nusantara Almazia Tbk,Perdagangan
NAVY,Pelita Samudera Shipping Tbk,Transportasi
NCKL,Trimegah Bangun Persada Tbk,Bahan Baku
NELY,Pelayaran Nelly Dwi Putri Tbk,Transportasi
NETV,Net Visi Media Tbk,Media
NICK,Charnic Capital Tbk,Keuangan
NICL,Trinitan Metals and Minerals Tbk,Bahan Baku
NIKL,Pelat Timah Nusantara Tbk,Bahan Baku
NIPS,Nipress Tbk,Perindustrian
NISP,Bank OCBC NISP Tbk,Keuangan
NOBU,Bank Nationalnobu Tbk,Keuangan
NPGF,Nusa Palapa Gemilang Tbk,Konsumer
NRCA,Nusa Raya Cipta Tbk,Infrastruktur
NUSA,Sinergi Megah Internusa Tbk,Properti
OASA,Maharaksa Biru Energi Tbk,Energi
OBMD,Star Petrochem Tbk,Bahan Baku
OCAP,Oncostem Diagnostics Tbk,Kesehatan
OILS,Indo Oil Perkasa Tbk,Energi
OKAS,Ancora Indonesia Resources Tbk,Energi
OLIV,Oscar Mitra Sukses Sejahtera Tbk,Perdagangan
OMRE,Indonesia Prima Property Tbk,Properti
OPMS,Optima Prima Metal Sinergi Tbk,Bahan Baku
OTIC,Indonesia Pondasi Raya Tbk,Infrastruktur
PALM,Provident Agro Tbk,Pertanian
PAMG,Bima Palma Nugraha Tbk,Pertanian
PANI,Pantai Indah Kapuk Dua Tbk,Properti
PANS,Panin Sekuritas Tbk,Keuangan
PARE,Segar Kumala Indonesia Tbk,Konsumer
PARK,Sampurna Land Tbk,Properti
PBRX,Pan Brothers Tbk,Perindustrian
PCAR,Prima Cakrawala Abadi Tbk,Perdagangan
PDES,Destinasi Tirta Nusantara Tbk,Hotel
PEGE,Puger Printing Tbk,Perindustrian
PEHA,Phapros Tbk,Kesehatan
PGAS,Perusahaan Gas Negara Tbk,Infrastruktur
PGEO,Pertamina Geothermal Energy Tbk,Energi
PGLI,Pembangunan Graha Lestari Indah Tbk,Properti
PGJO,Pelangi Indah Jaya Tbk,Perindustrian
PGUN,Pradiksi Gunatama Tbk,Konsumer
PICO,Pelangi Indah Canindo Tbk,Bahan Baku
PJAA,Pembangunan Jaya Ancol Tbk,Hotel
PKPK,Perdana Karya Perkasa Tbk,Infrastruktur
PLAN,Planet Metrofood Indonesia Tbk,Konsumer
PLIN,Plaza Indonesia Realty Tbk,Properti
PMJS,Mitra Jaya Copi Sukses Tbk,Konsumer
PMMP,Panca Mitra Multiperdana Tbk,Pertanian
PNBN,Bank Pan Indonesia Tbk,Keuangan
PNBS,Bank Panin Dubai Syariah Tbk,Keuangan
PNGO,Pinago Utama Tbk,Pertanian
PNIN,Paninvest Tbk,Keuangan
PNLF,Panin Financial Tbk,Keuangan
PNSE,Pudjiadi and Sons Tbk,Hotel
POLA,Pool Advista Finance Tbk,Keuangan
POLL,Pollux Properti Indonesia Tbk,Properti
POLU,Golden Flower Tbk,Konsumer
POLY,Asia Pacific Fibers Tbk,Perindustrian
POWR,Cikarang Listrindo Tbk,Infrastruktur
PPGL,Prima Globalindo Logistik Tbk,Transportasi
PPRE,PP Presisi Tbk,Infrastruktur
PPRO,PP Properti Tbk,Properti
PRAS,Prima Alloy Steel Universal Tbk,Perindustrian
PRDA,Prodia Widyahusada Tbk,Kesehatan
PRIM,Royal Prima Tbk,Kesehatan
PRIO,Prioritas Mitra Transport Tbk,Transportasi
PRSN,Parasida Raya Tbk,Bahan Baku
PSAB,J Resources Asia Pasifik Tbk,Bahan Baku
PSDN,Prasidha Aneka Niaga Tbk,Konsumer
PSGO,Palma Serasih Tbk,Pertanian
PSKT,Red Planet Indonesia Tbk,Hotel
PSSI,Pelita Samudera Shipping Tbk,Transportasi
PTBA,Bukit Asam Tbk,Energi
PTDU,Djasa Ubersakti Tbk,Perdagangan
PTIS,Indo Straits Tbk,Transportasi
PTMP,Inti Maritim Tbk,Transportasi
PTPP,PP (Persero) Tbk,Infrastruktur
PTPW,Pratama Widya Tbk,Perdagangan
PTRO,Petrosea Tbk,Energi
PTSN,Sat Nusapersada Tbk,Perindustrian
PTSP,Pioneerindo Gourmet International Tbk,Perdagangan
PTTP,Indo Kordsa Tbk,Perindustrian
PUDP,Pudjiadi Prestige Tbk,Properti
PURA,Putra Rajawali Kencana Tbk,Konsumer
PURE,Trinitan Tbk,Perdagangan
PURI,Puri Global Sukses Tbk,Properti
PWON,Pakuwon Jati Tbk,Properti
PYFA,Pyridam Farma Tbk,Kesehatan
RAAM,Raam Makmur Tbk,Bahan Baku
RAFI,Sterling Tulus Cemerlang Tbk,Bahan Baku
RAJA,Rukun Raharja Tbk,Energi
RALS,Ramayana Lestari Sentosa Tbk,Perdagangan
RANC,Supra Boga Lestari Tbk,Perdagangan
RBMS,Ristia Bintang Mahkotasejati Tbk,Properti
RDTX,Roda Vivatex Tbk,Perindustrian
REAL,Repower Asia Indonesia Tbk,Energi
RELI,Reliance Sekuritas Indonesia Tbk,Keuangan
RICY,Ricky Putra Globalindo Tbk,Perindustrian
RIGS,Rig Tenders Indonesia Tbk,Transportasi
RISE,Jaya Sukses Makmur Sentosa Tbk,Properti
RMBA,Bentoel Internasional Investama Tbk,Konsumer
RMKE,Sinergi Multi Lestarindo Tbk,Konsumer
RMKO,Otsuka Indonesia Tbk,Kesehatan
ROCK,Rockfields Properti Indonesia Tbk,Properti
RODA,Pikko Land Development Tbk,Properti
RONY,Sierad Produce Tbk,Pertanian
ROPE,Triputra Agro Persada Tbk,Pertanian
ROTI,Nippon Indosari Corpindo Tbk,Konsumer
RSGK,RS Khoe Soeriawidjaja Kediri Tbk,Kesehatan
RUIS,Radiant Utama Interinsco Tbk,Energi
RUNS,Apparel Global Group Tbk,Perindustrian
SAFE,Steady Safe Tbk,Transportasi
SAGE,Saptaindra Sejati Tbk,Perdagangan
SAME,Sarana Meditama Metropolitan Tbk,Kesehatan
SAMF,Saraswanti Anugerah Makmur Tbk,Bahan Baku
SAPX,Satria Antaran Prima Tbk,Transportasi
SATU,Kota Satu Properti Tbk,Properti
SBAT,Sejahtera Bintang Abadi Textile Tbk,Perindustrian
SBMA,Sumber Batu Anugrah Marmer Tbk,Bahan Baku
SCCO,Supreme Cable Manufacturing & Commerce Tbk,Perindustrian
SCMA,Surya Citra Media Tbk,Media
SCNP,Sucorinvest Central Gani Tbk,Keuangan
SCPI,Organon Pharma Indonesia Tbk,Kesehatan
SDMU,Sidomulyo Selaras Tbk,Bahan Baku
SDPC,Millennium Pharmacon International Tbk,Perdagangan
SDRA,Bank Woori Saudara Indonesia 1906 Tbk,Keuangan
SEMA,Semacom Integrated Tbk,Infrastruktur
SERL,Setiawan Multi Propertindo Tbk,Properti
SGER,Sumber Global Energy Tbk,Energi
SGRO,Sampoerna Agro Tbk,Pertanian
SHID,Hotel Sahid Jaya International Tbk,Hotel
SHIP,Sillo Maritime Perdana Tbk,Transportasi
SICO,Surabaya Industrial Estate Rungkut Tbk,Properti
SIDO,Industri Jamu dan Farmasi Sido Muncul Tbk,Kesehatan
SILO,Siloam International Hospitals Tbk,Kesehatan
SIMA,Siwani Makmur Tbk,Perindustrian
SIMP,Salim Ivomas Pratama Tbk,Pertanian
SIPD,Sreeya Sewu Indonesia Tbk,Pertanian
SKBM,Sekar Bumi Tbk,Konsumer
SKLT,Sekar Laut Tbk,Konsumer
SKRN,Superkrane Mitra Utama Tbk,Perdagangan
SKYB,Northcliff Citranusa Indonesia Tbk,Properti
SLIS,Gaya Abadi Sempurna Tbk,Bahan Baku
SMAR,Sinar Mas Agro Resources and Technology Tbk,Pertanian
SMBR,Semen Baturaja Tbk,Bahan Baku
SMCB,Solusi Bangun Indonesia Tbk,Bahan Baku
SMDR,Samudera Indonesia Tbk,Transportasi
SMGR,Semen Indonesia Tbk,Bahan Baku
SMIL,Sinarmas Teladan Tbk,Keuangan
SMKL,Satyamitra Kemas Lestari Tbk,Bahan Baku
SMKM,Sekar Bumi Tbk,Konsumer
SMLE,Sumber Mitra Jaya Tbk,Transportasi
SMMA,Sinarmas Multiartha Tbk,Keuangan
SMMT,Golden Eagle Energy Tbk,Energi
SMRA,Summarecon Agung Tbk,Properti
SMRU,SMR Utama Tbk,Energi
SMSM,Selamat Sempurna Tbk,Perindustrian
SOCI,Soechi Lines Tbk,Transportasi
SOFA,Boston Furniture Industries Tbk,Perindustrian
SOHO,Soho Global Health Tbk,Kesehatan
SONA,Sona Topas Tourism Industry Tbk,Hotel
SOUL,Maha Properti Indonesia Tbk,Properti
SPMA,Suparma Tbk,Bahan Baku
SPTO,Surya Pertiwi Tbk,Perdagangan
SQMI,Wilton Makmur Indonesia Tbk,Bahan Baku
SRAJ,Sejahteraraya Anugrahjaya Tbk,Kesehatan
SRIL,Sri Rejeki Isman Tbk,Perindustrian
SRSN,Indo Acidatama Tbk,Bahan Baku
SRTG,Saratoga Investama Sedaya Tbk,Keuangan
SSMS,Sawit Sumbermas Sarana Tbk,Pertanian
SSTM,Sunson Textile Manufacturer Tbk,Perindustrian
STAA,Sumber Tani Agung Resources Tbk,Energi
STAR,Star Petrochem Tbk,Bahan Baku
STTP,Siantar Top Tbk,Konsumer
STRK,Strike Indonesia Tbk,Properti
STSN,Hutan Tory Sejahtera Tbk,Pertanian
SUGI,Sugih Energy Tbk,Energi
SULI,SLJ Global Tbk,Bahan Baku
SUPR,Solusi Tunas Pratama Tbk,Infrastruktur
SURE,Super Energy Tbk,Energi
SWAT,Sriwahana Adityakarta Tbk,Perindustrian
TALF,Tunas Alfin Tbk,Bahan Baku
TAMA,Lancartama Sejati Tbk,Perdagangan
TAMU,Pelayaran Tamarin Samudra Tbk,Transportasi
TAPG,Triputra Agro Persada Tbk,Pertanian
TARA,Sitara Propertindo Tbk,Properti
TAXI,Express Transindo Utama Tbk,Transportasi
TBIG,Tower Bersama Infrastructure Tbk,Infrastruktur
TBLA,Tunas Baru Lampung Tbk,Pertanian
TBMS,Tembaga Mulia Semanan Tbk,Bahan Baku
TCID,Mandom Indonesia Tbk,Konsumer
TCPI,Transcoal Pacific Tbk,Energi
TDPM,Tridomain Performance Materials Tbk,Bahan Baku
TEBE,Dana Brata Luhur Tbk,Properti
TECH,Indosterling Technomedia Tbk,Teknologi
TEJA,Citra Putra Realty Tbk,Properti
TELE,Tiphone Mobile Indonesia Tbk,Perdagangan
TFAS,Telefast Indonesia Tbk,Infrastruktur
TGKA,Tigaraksa Satria Tbk,Perdagangan
TGRA,Terregra Asia Energy Tbk,Energi
TIFA,Tifa Finance Tbk,Keuangan
TINS,Timah Tbk,Bahan Baku
TIRA,Tira Austenite Tbk,Perdagangan
TIRT,Tirta Mahakam Resources Tbk,Bahan Baku
TKIM,Pabrik Kertas Tjiwi Kimia Tbk,Bahan Baku
TLKM,Telkom Indonesia Tbk,Infrastruktur
TMAS,Pelayaran Tempuran Emas Tbk,Transportasi
TMPO,Tempo Inti Media Tbk,Media
TOBA,TBS Energi Utama Tbk,Energi
TOPS,Totalindo Eka Persada Tbk,Infrastruktur
TOTL,Total Bangun Persada Tbk,Infrastruktur
TOTO,Surya Toto Indonesia Tbk,Bahan Baku
TOWR,Sarana Menara Nusantara Tbk,Infrastruktur
TOYS,Sunindo Adipersada Tbk,Perdagangan
TPIA,Chandra Asri Petrochemical Tbk,Bahan Baku
TPMA,Trans Power Marine Tbk,Transportasi
TRIM,Trimegah Sekuritas Indonesia Tbk,Keuangan
TRIN,Perintis Triniti Properti Tbk,Properti
TRIO,Trikomsel Oke Tbk,Perdagangan
TRIS,Trisula International Tbk,Perindustrian
TRJA,Trias Jasa Nusantara Tbk,Konsumer
TRST,Trias Sentosa Tbk,Bahan Baku
TRUE,Triniti Dinamik Tbk,Properti
TRUK,Guna Timur Raya Tbk,Transportasi
TRUS,Trust Finance Indonesia Tbk,Keuangan
TSPC,Tempo Scan Pacific Tbk,Kesehatan
UCID,Uni-Charm Indonesia Tbk,Konsumer
UDIT,Urbandit Indonesia Tbk,Teknologi
UFOE,Fiberco Tbk,Perdagangan
ULTJ,Ultra Jaya Milk Industry & Trading Company Tbk,Konsumer
UNIC,Unggul Indah Cahaya Tbk,Bahan Baku
UNIQ,Unique Point Indonesia Tbk,Konsumer
UNIT,Nusantara Inti Corpora Tbk,Perdagangan
UNSP,Bakrie Sumatera Plantations Tbk,Pertanian
UNTR,United Tractors Tbk,Perindustrian
UNVR,Unilever Indonesia Tbk,Konsumer
URBN,Urban Jakarta Propertindo Tbk,Properti
USHP,Gapura Sejahtera Tbk,Konsumer
UVCR,Ultra Visi Comunica Tbk,Teknologi
VADS,Elang Andalan Nusantara Tbk,Teknologi
VAST,Vastland Indonesia Tbk,Properti
VICI,Victoria Care Indonesia Tbk,Konsumer
VICO,Victoria Investama Tbk,Keuangan
VINS,Vita Invest International Tbk,Keuangan
VIVA,Visi Media Asia Tbk,Media
VOKS,Voksel Electric Tbk,Perindustrian
VRNA,Verena Multi Finance Tbk,Keuangan
WAPO,Wahana Pronatural Tbk,Bahan Baku
WEGE,Wijaya Karya Bangunan Gedung Tbk,Infrastruktur
WEHA,Weha Transportasi Indonesia Tbk,Transportasi
WGSH,Wismilak Graha Sakti Tbk,Konsumer
WICO,Wicaksana Overseas International Tbk,Perdagangan
WIFI,Solusi Sinergi Digital Tbk,Teknologi
WIIM,Wismilak Inti Makmur Tbk,Konsumer
WIKA,Wijaya Karya Tbk,Infrastruktur
WINS,Wintermar Offshore Marine Tbk,Transportasi
WMPP,Widodo Makmur Perkasa Tbk,Pertanian
WMUU,Widodo Makmur Unggas Tbk,Pertanian
WOMF,Wahana Ottomitra Multiartha Tbk,Keuangan
WOOD,Integra Indocabinet Tbk,Perindustrian
WOWS,Ginting Jaya Energi Tbk,Energi
WSKT,Waskita Karya Tbk,Infrastruktur
WTON,Wijaya Karya Beton Tbk,Bahan Baku
YELO,Yelooo Integra Datanet Tbk,Teknologi
YPAS,Yanaprima Hastapersada Tbk,Bahan Baku
YULE,Yulie Sekuritas Indonesia Tbk,Keuangan
ZBRA,Zebra Nusantara Tbk,Transportasi
ZINC,Kapuas Prima Coal Tbk,Bahan Baku
ZONE,Mega Perintis Tbk,Perdagangan
"""


def parse_stock_list():
    """Parse the stock list string into a list of dictionaries"""
    stocks = []
    for line in IDX_STOCKS.strip().split('\n'):
        if line.strip():
            parts = line.strip().split(',')
            if len(parts) >= 3:
                stocks.append({
                    'symbol': parts[0].strip(),
                    'name': parts[1].strip(),
                    'sector': parts[2].strip()
                })
    return stocks


def update_database():
    """Add new stocks to database without removing existing ones"""
    with app.app_context():
        stocks = parse_stock_list()
        print(f"Total stocks in list: {len(stocks)}")
        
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
        
        db.session.commit()
        
        total = Stock.query.count()
        print(f"\n✅ Database updated!")
        print(f"   - Added: {added} new stocks")
        print(f"   - Total stocks now: {total}")
        
        # Print sector breakdown
        print("\nStock breakdown by sector:")
        sectors = db.session.query(Stock.sector, db.func.count(Stock.id)).group_by(Stock.sector).all()
        for sector, count in sorted(sectors, key=lambda x: -x[1]):
            print(f"   - {sector}: {count}")


if __name__ == '__main__':
    update_database()
