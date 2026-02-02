import os
from dotenv import load_dotenv
import streamlit as st
from googleapiclient.discovery import build
import pandas as pd


# Load environment variables from .env file
load_dotenv()

developerKey = os.getenv("developerKey")

youtube = build('youtube', 'v3', developerKey=developerKey)

def video_search(youtube, q='python 自動化', maxResults=50):
    
    responce = youtube.search().list(
        part = "snippet",
        q = q,
        maxResults = maxResults,
        order = "viewCount",
        type = "video"
    ).execute()
    
    items_id = []
    items = responce['items']
    for item in items:
        item_id = {}
        item_id['video_id']= item['id']['videoId']
        item_id['channel_id'] = item['snippet']['channelId']
        items_id.append(item_id)
    df_video = pd.DataFrame(items_id)
    return df_video


def get_results(df_video,threshold=5000):
    
    channel_ids = df_video['channel_id'].unique().tolist()
    subscriber_list = youtube.channels().list(
        id = ",".join(channel_ids),
        part = "statistics",
        fields = "items(id,statistics(subscriberCount))"
    ).execute()
    subscribers = []
    for item in subscriber_list['items']:
        subscriber = {}
        if len(item['statistics']) > 0:
            subscriber['channel_id'] = item['id']
            subscriber['subscriber_count'] = int(item['statistics']['subscriberCount'])
        else:
            subscriber['channel_id'] = item['id']
        subscribers.append(subscriber)
    
    df_subscribers = pd.DataFrame(subscribers)
    df = pd.merge(left = df_video, right = df_subscribers, on = 'channel_id')
    df_extracted = df[df['subscriber_count'] < threshold]
    video_ids = df_extracted['video_id'].tolist()
    videos_list = youtube.videos().list(
        id = ",".join(video_ids),
        part = "snippet,statistics",
        fields = "items(id,snippet(title),statistics(viewCount))"
    ).execute()
    videos_info = []
    items = videos_list['items']
    
    for item in items:
        video_info = {}
        video_info['video_id'] = item['id']
        video_info['title'] = item['snippet']['title']
        video_info['view_count'] = item['statistics']['viewCount']
        videos_info.append(video_info)
    
    df_videos_info = pd.DataFrame(videos_info)
    results = pd.merge(left=df_extracted, right=df_videos_info, on='video_id')
    results = results.loc[:,['video_id', 'title', 'view_count', 'subscriber_count', 'channel_id']]
    return results


# Streamlitアプリケーションの構築

st.title('Youtube分析アプリ')
st.sidebar.write('## クエリと閾値の設定')
st.sidebar.write('### 検索クエリの入力')
query = st.sidebar.text_input('検索クエリを入力してください', 'Python 自動化')

st.sidebar.write('### チャンネル登録者数の閾値設定')
threshold = st.sidebar.slider('チャンネル登録者数の閾値を設定してください', 0, 1000000, 50000, step=5000)

st.write('### 選択中のパラメータ')
st.write(f'・検索中のクエリ: {query}')
st.write(f'・チャンネル登録者数の閾値: {threshold}')


comment = st.empty()
comment.write('検索中です。しばらくお待ちください...')
df_video = video_search(youtube, q=query, maxResults=10)
results = get_results(df_video, threshold=threshold)
comment.empty()
comment.write(f'### 検索結果 該当件数: {len(results)}件')
st.dataframe(results)

st.write('### 動画再生')
video_id = st.text_input('動画IDを入力してください')
st.write('こちらに動画が表示されます。')
url = f'https://www.youtube.com/watch?v={video_id}'
video_field = st.empty()

if st.button('ビデオ表示'):
    if len(video_id) > 0:
        try:
            video_field.video(url)
        except Exception as e:
            st.error(f'動画の表示中にエラーが発生しました: {e}')
    else:
        st.error('動画IDが入力されていません。')
