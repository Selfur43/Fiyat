"""Purchasing Intelligence: sequential imports, selectable Master, review and dashboard."""
import os,time,io
from datetime import date
import pandas as pd
import streamlit as st
import plotly.express as px
from storage import connect,add_master,resolve,save_quotes,ensure_business,save_base
from excel_engine import extract_excel
from quote_parser import parse_mail
from cbd_engine import extract_cbd
from analytics_engine import compare,annual_volumes
st.set_page_config(page_title='Purchasing Intelligence',page_icon='📊',layout='wide')
st.title('Purchasing Intelligence | Satın Alma Analiz Merkezi')
st.caption('Kaynak yükle → Kayıtlardan kimlik seç → Yeni teklifi incele → Fiyat karşılaştır → Dashboard')
st.warning('Şirketin gizli tekliflerini yalnızca BT onaylı ortamda kullanın. Community Cloud yerel SQLite kalıcılığını garanti etmez.')
c=connect(os.getenv('PURCHASING_DB','/tmp/purchasing_unified.sqlite3'));ensure_business(c)
page=st.sidebar.radio('Sayfa',['1. Excel Kaynakları','2. Akıllı Material / Supplier Master','3. MSG / CBD Teklifleri','4. Fiyat Karşılaştırması','5. Dashboard & Veri Kalitesi'])
def query(sql,params=()):return pd.read_sql_query(sql,c,params=params)
def show(df):st.dataframe(df.head(500).astype(str),width='stretch',hide_index=True)
if page.startswith('1.'):
 st.subheader('Excel Kaynak Yönetimi')
 with st.form('excel_upload'):
  files=st.file_uploader('Aylık satın alma, fiyat listesi ve numune takip',type=['xlsx','xlsm'],accept_multiple_files=True)
  go=st.form_submit_button('Dosyaları sırayla işle',type='primary')
 if go:
  for f in files or []:
   started=time.perf_counter()
   with st.status(f'{f.name} işleniyor',expanded=True) as box:
    try:
     rows,issues=extract_excel(f.getvalue(),f.name)
     if not rows:box.update(label='Tanınan kayıt bulunamadı',state='error');show(pd.DataFrame(issues));continue
     added=save_base(c,f.name,f.getvalue(),rows)
     box.update(label=f'{len(rows)} kayıt / {time.perf_counter()-started:.1f} sn',state='complete')
     st.info('Kaydedildi' if added else 'Aynı içerik daha önce yüklenmiş')
     if issues:show(pd.DataFrame(issues))
    except Exception as e:box.update(label='Hata',state='error');st.error(f'{type(e).__name__}: {e}')
 show(query('SELECT filename,count FROM base_imports'))
 st.metric('Ham veri kaydı',query('SELECT COUNT(*) n FROM base_rows').iloc[0]['n'])
elif page.startswith('2.'):
 st.subheader('Akıllı Kimlik Eşleştirme')
 st.info('Ürün ve tedarikçiyi tek tek yazmak yerine Excel ve tekliflerden gelen kayıtları seç. Yalnızca gerçekten aynı olduklarını doğruladığında onayla.')
 t1,t2=st.tabs(['📦 Malzemeler','🏭 Tedarikçiler'])
 for tab,kind in [(t1,'material'),(t2,'supplier')]:
  with tab:
   col='code' if kind=='material' else 'supplier'
   sources=query(f'SELECT DISTINCT {col} value FROM base_rows WHERE {col} IS NOT NULL UNION SELECT DISTINCT {col} value FROM quotes WHERE {col} IS NOT NULL ORDER BY value')
   approved=query('SELECT alias,canonical FROM masters WHERE kind=?',(kind,))
   known=set(approved.alias) if not approved.empty else set()
   pending=sources[~sources.value.str.upper().isin(known)] if not sources.empty else sources
   a,b,d=st.columns(3);a.metric('Bulunan',len(sources));b.metric('Onaylı',len(approved));d.metric('İnceleme',len(pending))
   st.markdown('#### 1. Kaynaktan seçim yap')
   search=st.text_input('Kod / isim ara',key='lookup_'+kind)
   options=[x for x in sources.value.tolist() if search.casefold() in x.casefold()]
   if options:
    selected=st.selectbox('Eşleştirilecek '+('malzeme' if kind=='material' else 'tedarikçi'),options,key='pick_'+kind)
    st.markdown('#### 2. Onaylı kimliği belirle')
    existing=sorted(approved.canonical.unique()) if not approved.empty else []
    choice=st.selectbox('Mevcut kimliği kullan veya yeni oluştur',['Yeni kimlik']+existing,key='idchoice_'+kind)
    new=st.text_input('Yeni Canonical ID',placeholder='PART-001' if kind=='material' else 'SUP-001',key='newid_'+kind) if choice=='Yeni kimlik' else choice
    if st.button('✅ Seçilen eşleştirmeyi onayla',key='approve_'+kind,type='primary'):
     try:add_master(c,kind,selected,new);st.success('Eşleştirme kaydedildi');st.rerun()
     except Exception as e:st.error(str(e))
    st.markdown('#### 3. Kaynakta nerede geçtiğini kontrol et')
    show(query(f'SELECT source,sheet,cell,code,supplier,name,price,currency FROM base_rows WHERE {col}=? LIMIT 100',(selected,)))
   else:st.info('Henüz seçilebilecek kayıt yok. Önce kaynak yükle.')
   st.markdown('#### Onaylı eşleştirmeler')
   show(approved)
   st.download_button('Master CSV indir',approved.to_csv(index=False).encode('utf-8-sig'),file_name=f'{kind}_master.csv',key='dl_'+kind)
elif page.startswith('3.'):
 st.subheader('Yeni Outlook / CBD Teklifleri')
 with st.form('offers'):
  files=st.file_uploader('MSG, EML veya CBD Excel',type=['msg','eml','xlsx'],accept_multiple_files=True)
  go=st.form_submit_button('Teklifleri sırayla incele',type='primary')
 if go:
  for f in files or []:
   with st.status(f.name,expanded=True) as box:
    try:
     quotes,issues=extract_cbd(f.getvalue(),f.name) if f.name.lower().endswith('.xlsx') else parse_mail(f.getvalue(),f.name)
     if quotes:save_quotes(c,f.name,f.getvalue(),quotes)
     box.update(label=f'{len(quotes)} teklif adayı',state='complete' if quotes else 'error')
     if issues:show(pd.DataFrame(issues))
    except Exception as e:box.update(label='Hata',state='error');st.error(f'{type(e).__name__}: {e}')
 st.markdown('#### Teklif adayları')
 show(query('SELECT code,supplier,price,currency,sent_at,location,status FROM quotes ORDER BY id DESC'))
 st.caption('Eski alıntılanmış tabloların güncelliği otomatik garanti edilmez. Tüm yeni teklifler inceleme gerektirir.')
elif page.startswith('4.'):
 st.subheader('Malzeme Fiyat Karşılaştırması')
 codes=query('SELECT DISTINCT code FROM base_rows UNION SELECT DISTINCT code FROM quotes ORDER BY code')
 options=codes.code.tolist() if not codes.empty else []
 if options:
  code=st.selectbox('Malzeme kodu',options)
  canonical=resolve(c,'material',code)
  st.write('Onaylı Material ID:',canonical or 'Henüz onaylanmadı')
  source=query('SELECT supplier,price,currency,unit,source,sheet,cell FROM base_rows WHERE code=? AND price IS NOT NULL',(code,))
  offers=query('SELECT supplier,price,currency,sent_at,location,status FROM quotes WHERE code=?',(code,))
  show(source);show(offers)
  st.markdown('#### Doğrulanmış karşılaştırma girdileri')
  old=st.number_input('Mevcut EUR/adet',min_value=0.0);new=st.number_input('Yeni EUR/adet',min_value=0.0);qty=st.number_input('Onaylı yıllık adet',min_value=0.0)
  if old>0 and new>0 and qty>0:
   result=compare(old,new,qty)
   a,b,d=st.columns(3);a.metric('Birim fark',f'{result["unit_difference"]:.2f} EUR');b.metric('Fiyat avantajı',f'{result["price_difference_pct"]:.2f}%');d.metric('Potansiyel yıllık tasarruf',f'{result["potential_saving"]:,.2f} EUR')
 else:st.info('Önce Excel veya teklif yükle.')
else:
 st.subheader('Executive Dashboard ve Veri Kalitesi')
 raw=query('SELECT code,supplier,kind,year,month,quantity,price,currency,source,cell FROM base_rows')
 offers=query('SELECT code,supplier,price,currency,status FROM quotes')
 a,b,d=st.columns(3);a.metric('Kaynak kayıtları',len(raw));b.metric('Teklif adayları',len(offers));d.metric('Onaylı kimlik',len(query('SELECT * FROM masters')))
 if not raw.empty:
  price=raw[raw.kind=='PRICE'].copy()
  if not price.empty:
   price['price']=pd.to_numeric(price.price,errors='coerce')
   fig=px.bar(price.dropna(subset=['price']).head(100),x='code',y='price',color='supplier',title='Kaynak birim fiyatları (orijinal para birimleri, doğrudan kıyaslanamaz)')
   st.plotly_chart(fig,width='stretch')
  st.markdown('#### Yıllık hacim analizi')
  vol=raw[raw.kind=='ACTUAL_MONTHLY'].copy()
  if not vol.empty:
   vol['quantity']=pd.to_numeric(vol.quantity,errors='coerce')
   summary=vol.groupby(['year','code','supplier'],as_index=False).quantity.sum()
   show(summary)
 st.markdown('#### İnceleme kuyruğu')
 show(offers[offers.status=='REVIEW_REQUIRED'] if not offers.empty else offers)
