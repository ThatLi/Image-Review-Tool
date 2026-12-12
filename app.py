"""Run with: streamlit run app.py"""
import csv
import io
import json
import os
from pathlib import Path

import streamlit as st
from scanner import scan_folder, save_json, assess, models, export_kept

st.set_page_config(page_title='Photo Scout',page_icon='ðŸ“·',layout='wide')
# Streamlit fades stale containers during reruns; keep photo previews comparable.
# These frontend attributes may need updating when upgrading Streamlit.
st.html("""
<style>
[data-stale="true"]:has([data-testid="stImage"]),
[data-testid="stImage"][data-stale="true"] {
    opacity: 1 !important;
}
</style>
""")
st.title('Photo Scout')
st.caption('Find similar shots. Spot possible defects. You make the final choice. Originals stay untouched.')

with st.sidebar:
    st.header('Scan a folder')
    source = st.text_input('Local photo folder',placeholder='G:/My Drive/Photos/Event')
    output = Path(st.text_input('Results folder',value=str(Path.cwd()/'results'))).expanduser().resolve()
    distance = st.slider('Similarity distance',0,16,6,help='Higher values group more loosely. Groups may include chains of similar photos.')
    blur_limit = st.number_input('Possible blur below',min_value=0.0,value=100.0,help='Sharpness is a heuristic. Calibrate on your own photos; this is not a universal cutoff.')
    scan = st.button('Scan / refresh',type='primary',width='stretch')
    st.caption('PNG, JPG, JPEG, HEIC and HEIF, including subfolders. Make your Drive folder available offline first.')

if scan:
    try:
        bar = st.progress(0,text='Reading photosâ€¦')
        with st.spinner('Scanningâ€¦'):
            scan_folder(source,output,distance,lambda n,total:bar.progress(n/total,text=f'Photo {n} of {total}'))
        bar.empty()
        st.success('Scan saved. Originals were only read.')
    except Exception as exc:
        st.error(f'Scan failed: {exc}')

manifest_path = output/'manifest.json'
if not manifest_path.exists():
    st.info('Enter a local folder and scan it, or point Results folder at an existing scan.')
    st.stop()
try:
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    photos = manifest['photos']
    reviews_path = output/'reviews.json'
    reviews = json.loads(reviews_path.read_text(encoding='utf-8')) if reviews_path.exists() else {}
except (OSError,ValueError,KeyError) as exc:
    st.error(f'Cannot load results: {exc}'); st.stop()

st.caption(f"Source: {manifest['source']}")
a,b,c = st.columns(3)
a.metric('Photos',len(photos)); b.metric('Similarity groups',len({p['group'] for p in photos})); c.metric('Read errors',len(manifest['errors']))
if manifest['errors']:
    with st.expander('Files that could not be read'):
        st.dataframe(manifest['errors'],width='stretch')

with st.sidebar:
    st.divider()
    st.header('Optional SoCLaaS review')
    key = st.text_input('API key',type='password',value=os.environ.get('SOCLAAS_API_KEY',''))
    model = st.text_input('Vision model ID',value=os.environ.get('SOCLAAS_MODEL',''))
    if st.button('Show available model capabilities'):
        try:
            if not key: raise ValueError('Provide an API key first.')
            st.json(models(key))
        except Exception as exc:
            st.error(f'Model lookup failed: {exc}')
    st.caption('Choose a model with image/vision input support from the capabilities above.')
    consent = st.checkbox('Allow sending photo previews to SoCLaaS')
    batch = st.number_input('Maximum photos per AI run',min_value=1,max_value=500,value=20)
    ai_run = st.button('Analyze unreviewed photos',disabled=not(consent and key and model))
    st.caption('Sends up to 1600px previews, without EXIF metadata. Assessments are cached by image content and model. Eyes are unassessed until this runs.')

if ai_run:
    todo = [p for p in photos if not p.get('ai') or p['ai'].get('model')!=model][:int(batch)]
    bar = st.progress(0,text='Analyzingâ€¦')
    for n,photo in enumerate(todo):
        try:
            result = assess(photo,key,model)
            # Identical file contents share the result.
            for other in photos:
                if other['sha256']==photo['sha256']:
                    other['ai'] = dict(result,model=model)
            save_json(manifest_path,manifest)
        except Exception as exc:
            st.error(f"AI review stopped at {photo['name']}: {exc}")
            break
        bar.progress((n+1)/len(todo),text=f'Assessed {n+1} of {len(todo)}')
    bar.empty()

counts = {}
for p in photos: counts[p['group']] = counts.get(p['group'],0)+1

def decision_for(p):
    review = reviews.get(p['id'],{})
    return review.get('decision','Undecided') if review.get('sha256')==p['sha256'] else 'Undecided'

def flagged(p):
    return p['sharpness'] < blur_limit or p.get('ai',{}).get('eyes')=='closed' or p.get('ai',{}).get('blur')=='yes'

left,right = st.columns(2)
mode = left.selectbox('Show',['All photos','Similar photos','Possible defects','Unreviewed','Keep','Reject'])
search = right.text_input('Search filename / path')
visible = [p for p in photos if search.casefold() in p['path'].casefold() and (
    mode=='All photos' or mode=='Similar photos' and counts[p['group']]>1 or
    mode=='Possible defects' and flagged(p) or
    mode=='Unreviewed' and decision_for(p)=='Undecided' or
    mode in {'Keep','Reject'} and decision_for(p)==mode)]
visible.sort(key=lambda p:(p['group'],-p['sharpness']))
st.caption('Within each group, the sharpest measured photo appears first. This is a starting point, not an aesthetic judgment.')
pages = max(1,(len(visible)+23)//24)
page = st.number_input(f'Page ({len(visible)} matching photos)',min_value=1,max_value=pages,value=1,key=f'page_{mode}_{search}_{pages}')
for start in range((page-1)*24,min(page*24,len(visible)),3):
    for col,p in zip(st.columns(3),visible[start:min(start+3,page*24)]):
        with col,st.container(border=True):
            if Path(p['thumbnail']).is_file():
                st.image(p['thumbnail'],width='stretch')
            else: st.warning('Preview missing. Refresh the scan.')
            st.markdown(f"**Group {p['group']} Â· {counts[p['group']]} photo(s)**")
            st.text(p['name'])
            st.caption(f"{p['width']} Ã— {p['height']} Â· Sharpness {p['sharpness']:.1f}")
            if p['sharpness'] < blur_limit: st.warning('Possible blur â€” check subject detail')
            ai = p.get('ai',{})
            st.caption(f"Eyes: {ai.get('eyes','not assessed')} Â· AI blur: {ai.get('blur','not assessed')}")
            if ai: st.caption(ai['reason'])
            with st.expander('Larger preview and path'):
                if Path(p['thumbnail']).exists(): st.image(p['thumbnail'])
                st.text(p['path'])
            old = reviews.get(p['id'],{})
            # Invalidate old review decisions when original contents change.
            previous = old.get('decision','Undecided') if old.get('sha256')==p['sha256'] else 'Undecided'
            decision = st.radio('Your decision',['Undecided','Keep','Reject'],index=['Undecided','Keep','Reject'].index(previous),horizontal=True,key=f"{output}_{p['id']}_{p['sha256']}")
            if decision != previous:
                reviews[p['id']] = dict(decision=decision,sha256=p['sha256'])
                save_json(reviews_path,reviews)
                st.rerun()

buffer = io.StringIO(newline='')
writer = csv.writer(buffer)
writer.writerow(['path','group','sharpness','eyes','ai_blur','decision'])
for p in photos:
    review=reviews.get(p['id'],{})
    decision=review.get('decision','Undecided') if review.get('sha256')==p['sha256'] else 'Undecided'
    # Prevent spreadsheet formula execution from specially named files.
    path=p['path']; path="'"+path if path.startswith(('=','+','-','@')) else path
    writer.writerow([path,p['group'],p['sharpness'],p.get('ai',{}).get('eyes','not assessed'),p.get('ai',{}).get('blur','not assessed'),decision])
st.download_button('Download review CSV',buffer.getvalue().encode('utf-8-sig'),'photo-review.csv','text/csv')
st.caption('Reject is only a saved label. This application has no original-photo delete, move, or overwrite action.')


st.divider()
st.subheader('Export Keep photos')
keep_count = sum(decision_for(p)=='Keep' for p in photos)
st.caption(f'{keep_count} photo(s) marked Keep across all groups and filters. Copies retain their subfolders; existing files are skipped.')
destination = st.text_input('Export destination folder',placeholder='D:/Photos/Selected',key='export_destination')
st.caption('Choose a folder outside the original photo folder and results folder. A new folder will be created if needed.')
if st.button('Export Keep photos',disabled=not destination.strip() or keep_count==0):
    try:
        target = Path(destination).expanduser().resolve()
        if target == output or output in target.parents or target in output.parents:
            raise ValueError('Choose an export folder separate from the results folder (neither inside the other).')
        with st.spinner('Copying Keep photos...'):
            exported = export_kept(manifest,reviews,destination)
        st.success(f"Copied {len(exported['copied'])} photo(s); skipped {len(exported['skipped'])} existing file(s); {len(exported['errors'])} error(s). Originals were not changed.")
        if exported['errors']:
            st.warning('Some photos could not be copied. See the errors below.')
            st.dataframe(exported['errors'],width='stretch')
        if exported['skipped']:
            with st.expander('Existing files skipped without overwriting'):
                st.write(exported['skipped'])
    except (OSError,ValueError) as exc:
        st.error(f'Export failed: {exc}')
