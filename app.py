import os,time,io
import pandas as pd
import streamlit as st
from quote_parser import parse_mail
from storage import connect,add_master,resolve,save_quotes
st.set_page_config(page_title='Purchasing Intelligence',layout='wide',page_icon='📊')
st.title('Purchasing Intelligence | Teklif Merkezi')
st.warning('Şirket verilerini yalnızca BT onaylı ortamda yükleyin. Community Cloud yerel SQLite kalıcılığını garanti etmez.')
c=connect(os.getenv('PURCHASING_DB','/tmp/purchasing_quotes.sqlite3'))
page=st.sidebar.radio('Bölüm',['Material / Supplier Master','Yeni MSG ve Teklifler','Teklif İnceleme'])
if page=='Material / Supplier Master':
 st.subheader('Malzeme ve tedarikçi eşleştirmeleri')
 st.info('Farklı kodları veya tedarikçi isimlerini yalnızca doğruladıktan sonra aynı merkezi ID altında birleştirin.')
 t1,t2=st.tabs(['Malzeme Kimlikleri','Tedarikçi Kimlikleri'])
 for tab,kind in [(t1,'material'),(t2,'supplier')]:
  with tab:
   rows=pd.read_sql_query('SELECT alias AS "Kaynak kodu / adı",canonical AS "Onaylı merkezi ID" FROM masters WHERE kind=? ORDER BY alias',c,params=(kind,))
   a,b,d=st.columns(3);a.metric('Onaylı eşleştirme',len(rows));b.metric('Benzersiz kimlik',rows['Onaylı merkezi ID'].nunique() if not rows.empty else 0);d.metric('İnceleme',0)
   with st.form('master_'+kind):
    alias=st.text_input('Kaynakta görülen '+('malzeme kodu' if kind=='material' else 'tedarikçi adı'))
    canonical=st.text_input('Onaylı merkezi ID',help='Örn. PART-001 veya SUP-001')
    if st.form_submit_button('Eşleştirmeyi kaydet',type='primary'):
     try:add_master(c,kind,alias,canonical);st.success('Eşleştirme kaydedildi');st.rerun()
     except Exception as exc:st.error(str(exc))
   search=st.text_input('Eşleştirmelerde ara',key='search_'+kind)
   if search and not rows.empty:rows=rows[rows.astype(str).apply(lambda x:x.str.contains(search,case=False,regex=False)).any(axis=1)]
   st.dataframe(rows,width='stretch',hide_index=True)
   st.download_button('CSV indir',rows.to_csv(index=False).encode('utf-8-sig'),file_name=f'{kind}_master.csv')
elif page=='Yeni MSG ve Teklifler':
 st.subheader('Outlook tekliflerini içe aktar')
 st.caption('Her dosya sırayla işlenir. HTML tablolar ve açık fiyat cümleleri ayrı adaylar olarak çıkarılır.')
 with st.form('upload'):
  files=st.file_uploader('MSG / EML dosyaları',type=['msg','eml'],accept_multiple_files=True)
  run=st.form_submit_button('Teklifleri sırayla işle',type='primary')
 if run:
  for f in files or []:
   start=time.perf_counter()
   with st.status(f'{f.name}: inceleniyor',expanded=True) as box:
    try:
     quotes,issues=parse_mail(f.getvalue(),f.name)
     if quotes:save_quotes(c,f.name,f.getvalue(),quotes)
     box.update(label=f'{f.name}: {len(quotes)} teklif adayı, {time.perf_counter()-start:.1f} sn',state='complete')
     if issues:st.dataframe(pd.DataFrame(issues),width='stretch',hide_index=True)
    except Exception as exc:box.update(label='Okuma hatası',state='error');st.error(f'{type(exc).__name__}: {exc}')
 st.info('Alıntılanmış eski tablolar, HTML dönüşümleri ve satır güncellemeleri manuel doğrulama gerektirebilir. Sıfır aday, sıfır teklif olduğu anlamına gelmez.')
else:
 st.subheader('Teklif adayları ve doğrulama')
 df=pd.read_sql_query('SELECT id,code,supplier,price,currency,sent_at,location,status FROM quotes ORDER BY id DESC',c)
 a,b,d=st.columns(3);a.metric('Teklif adayı',len(df));b.metric('İnceleme bekleyen',sum(df.status=='REVIEW_REQUIRED') if not df.empty else 0);d.metric('Onaylı',sum(df.status=='APPROVED') if not df.empty else 0)
 query=st.text_input('Material Code ara')
 if query and not df.empty:df=df[df.code.str.contains(query,case=False,regex=False)]
 st.dataframe(df.head(500),width='stretch',hide_index=True)
 if not df.empty:
  st.markdown('#### Kimlik doğrulama')
  code=st.selectbox('Malzeme',sorted(df.code.unique()))
  st.write('Material Master:',resolve(c,'material',code) or 'Onay bekliyor')
  suppliers=sorted(df[df.code==code].supplier.dropna().unique())
  if suppliers:
   supplier=st.selectbox('Tedarikçi',suppliers)
   st.write('Supplier Master:',resolve(c,'supplier',supplier) or 'Onay bekliyor')
