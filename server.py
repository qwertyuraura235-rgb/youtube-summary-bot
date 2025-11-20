from flask import Flask, request, jsonify
from youtube_transcript_api import YouTubeTranscriptApi
from openai import OpenAI
import re

app = Flask(__name__)

# ==========================================
# [중요] 아래 따옴표 안에 본인의 OpenAI API 키를 넣으세요
# ==========================================
client = OpenAI(api_key="csk-5rpwefhw26yfn3c4hwhhn96d4885dyncyj6j9h4jjrtr3kyc") 

def extract_video_id(url):
    video_id = None
    patterns = [
        r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',
        r'(?:youtu\.be\/)([0-9A-Za-z_-]{11})',
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

@app.route('/summarize', methods=['POST'])
def summarize_video():
    data = request.json
    video_url = data.get('url')
    print(f"요청 받음: {video_url}")

    video_id = extract_video_id(video_url)
    if not video_id:
        return jsonify({'message': '유효하지 않은 유튜브 URL입니다.'}), 400

    try:
        # 자막 추출 (한국어 우선, 없으면 영어)
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id, languages=['ko', 'en'])
        full_text = " ".join([t['text'] for t in transcript_list])
        
        if len(full_text) > 10000:
            full_text = full_text[:10000] + "..."

        # GPT 요약 요청
        completion = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "너는 유튜브 영상 내용을 요약해주는 AI야. 다음 내용을 한국어로 핵심만 간결하게 3줄 요약해줘."},
                {"role": "user", "content": full_text}
            ]
        )

        summary_text = completion.choices[0].message.content
        return jsonify({'summary': summary_text})

    except Exception as e:
        print(f"에러: {e}")
        if "Could not retrieve a transcript" in str(e):
            return jsonify({'message': '이 영상은 자막이 없어 요약할 수 없습니다.'}), 200
        return jsonify({'message': f'서버 에러: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
