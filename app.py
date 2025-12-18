import streamlit as st
import random
import pandas as pd

# --- SAYFA AYARLARI ---
st.set_page_config(page_title="Turnuva Yöneticisi", layout="wide")

# --- BELLEK (SESSION STATE) YÖNETİMİ ---
if 'stage' not in st.session_state:
    st.session_state.stage = 'giris'
if 'oyuncular' not in st.session_state:
    st.session_state.oyuncular = []
if 'fikstur' not in st.session_state:
    st.session_state.fikstur = []
if 'mac_sonuclari' not in st.session_state:
    st.session_state.mac_sonuclari = {}

def reset_app():
    for key in st.session_state.keys():
        del st.session_state[key]
    st.session_state.stage = 'giris'
    st.rerun()

# --- PUAN DURUMU HESAPLAMA ---
def puan_durumu_hesapla():
    # Boş tablo iskeleti
    data = {o: {'O':0, 'G':0, 'B':0, 'M':0, 'AG':0, 'YG':0, 'AV':0, 'P':0} for o in st.session_state.oyuncular}
    
    for mac in st.session_state.fikstur:
        mid = mac['id']
        if mid in st.session_state.mac_sonuclari:
            s_ev, s_dep = st.session_state.mac_sonuclari[mid]
            
            if s_ev is not None and s_dep is not None:
                ev_sahibi = mac['ev_isim']
                deplasman = mac['dep_isim']
                
                # Verileri işle
                data[ev_sahibi]['O'] += 1
                data[deplasman]['O'] += 1
                data[ev_sahibi]['AG'] += s_ev
                data[ev_sahibi]['YG'] += s_dep
                data[deplasman]['AG'] += s_dep
                data[deplasman]['YG'] += s_ev
                
                if s_ev > s_dep:
                    data[ev_sahibi]['P'] += 3
                    data[ev_sahibi]['G'] += 1
                    data[deplasman]['M'] += 1
                elif s_ev < s_dep:
                    data[deplasman]['P'] += 3
                    data[deplasman]['G'] += 1
                    data[ev_sahibi]['M'] += 1
                else:
                    data[ev_sahibi]['P'] += 1
                    data[deplasman]['P'] += 1
                    data[ev_sahibi]['B'] += 1
                    data[deplasman]['B'] += 1
                
                data[ev_sahibi]['AV'] = data[ev_sahibi]['AG'] - data[ev_sahibi]['YG']
                data[deplasman]['AV'] = data[deplasman]['AG'] - data[deplasman]['YG']

    df = pd.DataFrame.from_dict(data, orient='index')
    df.index.name = 'Oyuncu'
    # Puan > Averaj > Atılan Gol sıralaması
    df = df.sort_values(by=['P', 'AV', 'AG'], ascending=False)
    return df

# --- ARAYÜZ (UI) ---

st.title("🏆 Profesyonel Lig Turnuvası")

# 1. AŞAMA: GİRİŞ
if st.session_state.stage == 'giris':
    st.info("Bu sistem önce İlk Yarı maçlarını bitirir, ardından İkinci Yarı (Rövanş) maçlarını başlatır.")
    
    col1, col2 = st.columns(2)
    with col1:
        sayi = st.number_input("Oyuncu Sayısı", min_value=2, max_value=20, value=4)
        if st.button("Kurulumu Başlat", type="primary"):
            st.session_state.oyuncu_sayisi = sayi
            st.session_state.stage = 'oyuncu_ekle'
            st.rerun()

# 2. AŞAMA: OYUNCU İSİMLERİ
elif st.session_state.stage == 'oyuncu_ekle':
    st.subheader("Oyuncu İsimleri")
    
    with st.form("oyuncu_form"):
        isimler = []
        cols = st.columns(2)
        for i in range(st.session_state.oyuncu_sayisi):
            with cols[i % 2]:
                ad = st.text_input(f"{i+1}. Oyuncu", key=f"oyuncu_{i}")
                isimler.append(ad)
        
        if st.form_submit_button("Takım Havuzuna Geç"):
            if all(isimler) and len(set(isimler)) == len(isimler): # İsimler benzersiz mi kontrolü
                st.session_state.oyuncular = isimler
                st.session_state.stage = 'takim_ekle'
                st.rerun()
            else:
                st.error("Lütfen tüm isimleri giriniz ve aynı ismi iki kez yazmayınız.")

# 3. AŞAMA: TAKIM GİRİŞİ VE FİKSTÜR
elif st.session_state.stage == 'takim_ekle':
    N = len(st.session_state.oyuncular)
    gerekli_takim = N * (N - 1)
    
    st.subheader("Takım Havuzu")
    st.warning(f"⚠️ Toplam **{gerekli_takim}** adet takım girmeniz gerekiyor.")
    
    takimlar_text = st.text_area("Takımları buraya yapıştırın (Her satıra bir tane):", height=250)
    
    if st.button("Fikstürü Oluştur ve Başlat", type="primary"):
        girilen_takimlar = [t.strip() for t in takimlar_text.split('\n') if t.strip()]
        
        if len(girilen_takimlar) < gerekli_takim:
            st.error(f"Eksik Takım! Şu an {len(girilen_takimlar)} adet var. {gerekli_takim} adet lazım.")
        else:
            # --- GARANTİLİ FİKSTÜR ALGORİTMASI ---
            
            # 1. Hafızayı temizle
            st.session_state.fikstur = []
            st.session_state.mac_sonuclari = {}
            
            # 2. Havuzu hazırla
            random.shuffle(girilen_takimlar)
            havuz = girilen_takimlar[:gerekli_takim]
            
            # 3. Eşleşmeleri (Pairing) oluştur
            eslesmeler = []
            for i in range(N):
                for j in range(i + 1, N):
                    eslesmeler.append((st.session_state.oyuncular[i], st.session_state.oyuncular[j]))
            
            # Eşleşme sırasını karıştır (Örn: Ali-Veli maçı 1. sırada olmasın diye)
            random.shuffle(eslesmeler)
            
            temp_ilk_yari = []
            temp_ikinci_yari = []
            takim_idx = 0
            
            # 4. Listeleri DOLDUR (Ama henüz birleştirme!)
            for p1, p2 in eslesmeler:
                # Takım çek
                tA = havuz[takim_idx]
                tB = havuz[takim_idx+1]
                takim_idx += 2
                
                # İlk Yarı Maçı
                temp_ilk_yari.append({
                    'id': 0, 
                    'devre': 1,
                    'ev_isim': p1, 'ev_takim': tA,
                    'dep_isim': p2, 'dep_takim': tB
                })
                
                # İkinci Yarı Maçı (Rövanş - Takımlar değişiyor)
                temp_ikinci_yari.append({
                    'id': 1,
                    'devre': 2,
                    'ev_isim': p2, 'ev_takim': tA, # p2, tA'yı aldı
                    'dep_isim': p1, 'dep_takim': tB  # p1, tB'yi aldı
                })
            
            # 5. LİSTELERİ KARIŞTIR (İsteğe Bağlı)
            # İlk yarının kendi içindeki maç sırasını karıştır
            random.shuffle(temp_ilk_yari)
            # İkinci yarının kendi içindeki maç sırasını karıştır (Rövanşlar aynı sırayla gitmek zorunda değilse)
            random.shuffle(temp_ikinci_yari)
            
            # 6. LİSTELERİ BİRLEŞTİR (Fikstür = İlk + İkinci)
            final_liste = temp_ilk_yari + temp_ikinci_yari
            
            # 7. ID Ataması Yap
            counter = 1
            for mac in final_liste:
                mac['id'] = counter
                counter += 1
            
            st.session_state.fikstur = final_liste
            st.session_state.stage = 'fikstur'
            st.rerun()

# 4. AŞAMA: MAÇ EKRANI
elif st.session_state.stage == 'fikstur':
    
    tab1, tab2 = st.tabs(["⚽ Fikstür", "📊 Puan Durumu"])
    
    with tab1:
        st.caption("Skorları girdikten sonra boş bir yere tıklayın veya Enter'a basın.")
        
        # Devreleri Görsel Olarak Ayır
        current_devre = 0
        
        for mac in st.session_state.fikstur:
            mid = mac['id']
            devre = mac['devre']
            
            # Başlık Kontrolü (Devre değiştiğinde başlık at)
            if devre != current_devre:
                if devre == 2:
                    st.markdown("---") # Araya çizgi
                st.markdown(f"### {'🏁 İLK YARI' if devre == 1 else '🔥 İKİNCİ YARI (RÖVANŞLAR)'}")
                current_devre = devre

            # Maç Kartı Tasarımı
            with st.container():
                c1, c2, c3, c4, c5 = st.columns([3, 1, 0.5, 1, 3])
                
                # Ev Sahibi
                with c1:
                    st.markdown(f"<div style='text-align: right; line-height:1.2'><b>{mac['ev_isim']}</b><br><span style='color:#555; font-size:0.85em'>[{mac['ev_takim']}]</span></div>", unsafe_allow_html=True)
                
                # Skorlar
                mevcut = st.session_state.mac_sonuclari.get(mid, (None, None))
                with c2:
                    s1 = st.number_input(f"s1_{mid}", value=mevcut[0], label_visibility="collapsed", key=f"skor1_{mid}", min_value=0)
                with c3:
                    st.markdown("<div style='text-align: center; font-weight:bold; margin-top: 5px'>-</div>", unsafe_allow_html=True)
                with c4:
                    s2 = st.number_input(f"s2_{mid}", value=mevcut[1], label_visibility="collapsed", key=f"skor2_{mid}", min_value=0)
                
                # Deplasman
                with c5:
                    st.markdown(f"<div style='text-align: left; line-height:1.2'><b>{mac['dep_isim']}</b><br><span style='color:#555; font-size:0.85em'>[{mac['dep_takim']}]</span></div>", unsafe_allow_html=True)
                
                # Kayıt
                if s1 is not None and s2 is not None:
                    st.session_state.mac_sonuclari[mid] = (s1, s2)
            
            st.markdown("<hr style='margin: 5px 0; border-top: 1px dashed #eee;'>", unsafe_allow_html=True)

    with tab2:
        st.subheader("Canlı Puan Durumu")
        df = puan_durumu_hesapla()
        st.dataframe(df, use_container_width=True)

    if st.button("🔴 Turnuvayı Sıfırla", on_click=reset_app):
        pass
