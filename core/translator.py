# -*- coding: utf-8 -*-
"""
«នាគហ្សង បកប្រែ» — Context-Aware Chinese-to-Khmer Drama Translation Engine
========================================================================
- Flexible Prompt Engine: Intelligently switches between Modern & Ancient Royal Court.
- Ancient/Historical/Palace: Uses authentic Khmer royal terminology (ព្រះករុណា, ព្រះមហាក្សត្រ, ទូលបង្គំ, មេទ័ព, សមរភូមិ).
- Modern/Urban/Romance/CEO: Uses natural modern spoken Khmer (លោកប្រធាន, ថៅកែ, ប៉ា, ម៉ាក់, ប្តី, ប្រពន្ធ) without royal terms.
- Supports Gemini 1.5 Flash / GPT-4o-mini LLM APIs + Neural Google Translate fallback.
"""

import os
import re
import json
import urllib.request
import urllib.parse
import concurrent.futures
from typing import List, Dict, Any, Tuple, Optional

# Ancient Royal Court / Historical Keywords to detect genre
ANCIENT_KEYWORDS = {
    '皇上', '皇帝', '陛下', '殿下', '王爷', '微臣', '臣妾', '奴才', '奴婢', '朕', '本王',
    '公主', '郡主', '王妃', '娘娘', '皇后', '贵妃', '主子', '驾到', '谢主隆恩', '万岁',
    '将军', '元帅', '沙场', '战场', '末将', '将士', '将领', '三军', '军营', '江山',
    '王位', '龙体', '圣旨', '旨意', '口谕', '参见', '启禀', '爱卿', '朝廷', '文武百官',
    '刺客', '江湖', '门派', '武功', '暗卫', '卑职', '大人', '府邸', '相公', '娘子'
}

# 1. Ancient / Imperial Palace / Historical Khmer Terminology
ANCIENT_PALACE_TERMS = {
    '皇上': 'ព្រះមហាក្សត្រ',
    '皇帝': 'ព្រះករុណា',
    '陛下': 'ព្រះករុណាថ្លៃវិសេស',
    '殿下': 'ព្រះអង្គ',
    '王爷': 'ព្រះអង្គម្ចាស់',
    '微臣': 'ទូលបង្គំ',
    '臣': 'ទូលបង្គំ',
    '奴才': 'ទូលបង្គំ',
    '奴婢': 'ខ្ញុំម្ចាស់',
    '臣妾': 'ខ្ញុំម្ចាស់',
    '朕': 'យើង',
    '本王': 'យើង',
    '公主': 'ព្រះនាង',
    '郡主': 'អ្នកម្នាង',
    '王妃': 'ព្រះជាយា',
    '娘娘': 'ព្រះមាតា',
    '皇后': 'ម្ចាស់ក្សត្រី',
    '贵妃': 'ព្រះស្នំឯក',
    '大人': 'លោកមន្ត្រី',
    '主子': 'ម្ចាស់',
    '驾到': 'យាងមកដល់ហើយ',
    '谢主隆恩': 'អរព្រះគុណព្រះករុណាថ្លៃវិសេស',
    '万岁': 'សូមព្រះអង្គមានព្រះជន្មយឺនយូរ',
    '战场': 'សមរភូមិ',
    '沙场': 'សមរភូមិ',
    '将军': 'មេទ័ព',
    '元帅': 'មេទ័ពធំ',
    '末将': 'ទូលបង្គំ',
    '将士': 'កងទ័ព',
    '将领': 'មេទ័ព',
    '三军': 'កងទ័ពទាំងបី',
    '军营': 'បន្ទាយទ័ព',
    '江山': 'រាជសម្បត្តិ',
    '王位': 'រាជបល្ល័ង្ក',
    '龙体': 'ព្រះរាជសុខភាព',
    '圣旨': 'ព្រះរាជសារ',
    '旨意': 'ព្រះរាជឱង្ការ',
    '口谕': 'ព្រះរាជបន្ទូល',
    '启禀': 'សូមក្រាបបង្គំទូល',
    '参见': 'សូមក្រាបថ្វាយបង្គំ',
    '爱卿': 'មន្ត្រីជាទីស្រឡាញ់',
    '朝廷': 'រាជរដ្ឋាភិបាលព្រះរាជា',
    '文武百官': 'មន្ត្រីរាជការទាំងអស់',
    '夫君': 'ស្វាមី',
    '相公': 'បងស្វាមី',
    '娘子': 'ភរិយា',
    '公子': 'អ្នកប្រុស',
    '少爷': 'អ្នកប្រុស',
    '姑娘': 'អ្នកនាង',
    '夫人': 'លោកជំទាវ',
    '老爷': 'លោកម្ចាស់',
    '老夫': 'ចាស់ទុំយើង',
}

# 2. Modern Urban / Romance / CEO / Family Khmer Terminology
MODERN_DRAMA_TERMS = {
    '老板': 'ថៅកែ',
    '董事长': 'លោកប្រធានក្រុមប្រឹក្សា',
    '总经理': 'អគ្គនាយក',
    '经理': 'អ្នកគ្រប់គ្រង',
    '总裁': 'លោកប្រធាន',
    '主管': 'ប្រធានផ្នែក',
    '助理': 'ជំនួយការ',
    '秘书': 'លេខា',
    '司机': 'អ្នកបើកឡាន',
    '保镖': 'អង្គរក្ស',
    '管家': 'លោកមេផ្ទះ',
    '少爷': 'អ្នកប្រុស',
    '小姐': 'អ្នកនាង',
    '夫人': 'អ្នកស្រី',
    '先生': 'លោក',
    '女士': 'លោកស្រី',
    '少夫人': 'អ្នកស្រីតូច',
    '老爷': 'លោកម្ចាស់ផ្ទះ',
    '太太': 'អ្នកស្រី',
    '老公': 'ប្តី',
    '老婆': 'ប្រពន្ធ',
    '亲爱的': 'សម្លាញ់ចិត្ត',
    '宝贝': 'កូនសម្លាញ់',
    '爸': 'ប៉ា',
    '爹': 'ប៉ា',
    '爹爹': 'ប៉ា',
    '父亲': 'លោកឪពុក',
    '妈': 'ម៉ាក់',
    '娘': 'ម៉ាក់',
    '娘亲': 'ម៉ាក់',
    '母亲': 'អ្នកម្តាយ',
    '哥哥': 'បងប្រុស',
    '大哥': 'បងធំ',
    '二哥': 'បងទីពីរ',
    '姐姐': 'បងស្រី',
    '大姐': 'បងស្រីធំ',
    '妹妹': 'ប្អូនស្រី',
    '弟弟': 'ប្អូនប្រុស',
    '儿子': 'កូនប្រុស',
    '女儿': 'កូនស្រី',
    '爷爷': 'លោកតា',
    '奶奶': 'លោកយាយ',
    '叔叔': 'ពូ',
    '阿姨': 'មីង',
}

# Fluent colloquial spoken Khmer polish (used ONLY in modern drama)
MODERN_FLUENT_REPLACEMENTS = [
    (r'តើអ្នកចង់បានអ្វី\??', 'ឯងចង់បានអី?'),
    (r'តើអ្នក\b', 'តើឯង'),
    (r'តើលោក\b', 'តើបង'),
    (r'ខ្ញុំស្រឡាញ់អ្នក', 'បងស្រឡាញ់អូន'),
    (r'អ្នកជាអ្នកណា\??', 'ឯងជាអ្នកណា?'),
    (r'ហេតុអ្វីបានជាអ្នក', 'ហេតុអ្វីបានជាឯង'),
    (r'អ្នកមិនដឹង', 'ឯងមិនដឹង'),
    (r'អ្នកត្រូវតែ', 'ឯងត្រូវតែ'),
    (r'ទៅឱ្យឆ្ងាយ', 'ចេញឱ្យឆ្ងាយទៅ!'),
    (r'មិនអីទេបាទ/ចាស', 'មិនអីទេ'),
    (r'លោកឪពុករបស់ខ្ញុំ', 'លោកឪពុកខ្ញុំ'),
    (r'អ្នកម្តាយរបស់ខ្ញុំ', 'អ្នកម្តាយខ្ញុំ'),
    (r'ក្រាបបង្គំទូលព្រះអង្គ', 'ជម្រាបជូនលោក'),
    (r'ក្រាបបង្គំទូល', 'ជម្រាបជូន'),
    (r'ក្រាបបង្គំ', 'គោរព'),
    (r'ក្រាបទូល', 'ប្រាប់'),
    (r'អរព្រះគុណព្រះអង្គ', 'អរគុណលោកច្រើន'),
    (r'ព្រះអម្ចាស់', 'លោកប្រធាន'),
    (r'ព្រះចៅអធិរាជ', 'លោកប្រធាន'),
    (r'ព្រះចៅ', 'លោកប្រធាន'),
    (r'ព្រះមហាក្សត្រ', 'លោកប្រធាន'),
    (r'ព្រះរាជា', 'លោកប្រធាន'),
    (r'ព្រះករុណាថ្លៃពិសេស', 'លោកប្រធាន'),
    (r'ព្រះករុណា', 'លោក'),
    (r'ព្រះអង្គ', 'លោក'),
    (r'រាជវាំង', 'ភូមិគ្រឹះ'),
    (r'ព្រះបរមរាជវាំង', 'ភូមិគ្រឹះ'),
    (r'ទ្រង់ត្រាស់', 'គាត់និយាយ'),
    (r'មានបន្ទូល', 'និយាយ'),
    (r'បន្ទូល', 'សម្តី'),
    (r'សោយទិវង្គត', 'ស្លាប់'),
    (r'សោយ', 'ញ៉ាំ'),
    (r'យាងទៅ', 'ទៅ'),
    (r'យាងមក', 'មក'),
    (r'យាង', 'អញ្ជើញ'),
    (r'រាជសារ', 'សារ'),
    (r'រាជបញ្ជា', 'បញ្ជា'),
    (r'រាជបល្ល័ង្ក', 'តំណែងប្រធាន'),
    (r'សមរភូមិ', 'ការងារ'),
    (r'ចម្បាំង', 'ការតស៊ូ'),
    (r'ទ្រង់', 'គាត់')
]

def detect_drama_genre(texts) -> str:
    """
    Analyzes Chinese dialogue lines to dynamically detect genre:
    Returns 'ancient' (Period/Palace/Wuxia) or 'modern' (Urban/Romance/CEO/Family).
    """
    combined = ' '.join(texts) if isinstance(texts, list) else str(texts or '')
    ancient_count = sum(1 for kw in ANCIENT_KEYWORDS if kw in combined)
    if ancient_count >= 1:
        return 'ancient'
    return 'modern'

def clean_and_purge_all_royal_terms(text: str, genre: str = 'modern') -> str:
    """
    Strips royal/palace words ONLY if genre is modern!
    If genre is ancient, preserves authentic Khmer royal terms intact!
    """
    if not text:
        return ""
    res = str(text)
    if genre == 'ancient':
        return res.strip()
    for pat, rep in MODERN_FLUENT_REPLACEMENTS:
        res = re.sub(pat, rep, res)
    return res.strip()

def detect_dialogue_role(zh_text: str = '', km_text: str = '', pitch_hz: Optional[float] = None) -> str:
    zh = str(zh_text or '').strip()
    km = str(km_text or '').strip()

    child_zh = ['宝宝', '孩子', '儿子', '女儿', '小家伙', '小朋友', '小宝贝', '乖乖', '淘气', '洗澡']
    child_km = ['កូន', 'កូនសម្លាញ់', 'កូនល្អ', 'អាល្អិត', 'ងូតទឹក']
    if any(k in zh for k in child_zh) or any(k in km for k in child_km):
        return 'child'

    elder_zh = ['老夫', '老身', '爷爷', '奶奶', '姥爷', '姥姥', '师父', '老爷子', '老人家', '朕老了', '老头']
    elder_km = ['លោកតា', 'លោកយាយ', 'ចាស់ព្រឹទ្ធាចារ្យ', 'ព្រឹទ្ធាចារ្យ']
    if any(k in zh for k in elder_zh) or any(k in km for k in elder_km):
        return 'elder'

    if pitch_hz and float(pitch_hz) > 0:
        f0 = float(pitch_hz)
        if f0 >= 240.0:
            return 'child'
        elif 165.0 <= f0 < 240.0:
            return 'female'
        elif 115.0 <= f0 < 165.0:
            return 'male'
        elif 65.0 <= f0 < 115.0:
            return 'elder'

    female_zh = ['妈', '妹', '姐', '女', '娘', '妻', '妾', '夫人', '姑娘', '她', '这女人', '丫鬟', '婆婆', '阿姨', '小姨', '老婆', '小姐', '母', '皇后', '贵妃', '王妃', '娘娘', '公主']
    male_zh = ['爸', '哥', '弟', '男', '爷', '夫君', '相公', '他', '少爷', '公子', '兄弟', '大人', '叔叔', '舅舅', '老公', '老板', '汉', '郎', '皇帝', '皇上', '将军', '王爷', '陛下', '殿下']

    female_km = ['នាង', 'អូន', 'អ្នកនាង', 'ម៉ាក់', 'ម៉ែ', 'កូនស្រី', 'អ្នកស្រី', 'ស្រី', 'ប្អូនស្រី', 'នារី', 'នាងខ្ញុំ', 'អ្នកម្តាយ', 'បងស្រី', 'ម្ចាស់ក្សត្រី', 'ព្រះនាង', 'ព្រះមាតា']
    male_km = ['បង', 'លោក', 'ពូ', 'ឪពុក', 'ប៉ា', 'កូនប្រុស', 'បុរស', 'ចៅហ្វាយ', 'ប្រុស', 'មេទ័ព', 'បងប្រុស', 'ខ្ញុំបាទ', 'ថៅកែ', 'អ្នកប្រុស', 'ព្រះមហាក្សត្រ', 'ព្រះករុណា', 'ព្រះអង្គ']

    f_score = sum(2 for k in female_zh if k in zh) + sum(1 for k in female_km if k in km)
    m_score = sum(2 for k in male_zh if k in zh) + sum(1 for k in male_km if k in km)

    if f_score > m_score:
        return 'female'
    elif m_score > f_score:
        return 'male'
    return 'male'

def detect_is_inner_monologue(zh_text: str = '', km_text: str = '') -> bool:
    zh = str(zh_text or '').strip()
    km = str(km_text or '').strip()
    if re.search(r'[\(（\[【].*?[\)）\]】]', zh) or re.search(r'[\(（\[【].*?[\)）\]】]', km):
        return True
    zh_mono = ['心想', '暗想', '暗道', '暗自', '心声', '心里想', '在心里', '独白', '旁白', '自言自语', '自语', '念叨']
    km_mono = ['គិតក្នុងចិត្ត', 'ក្នុងចិត្ត', 'គិតថា', 'សំឡេងក្នុងចិត្ត']
    if any(k in zh for k in zh_mono) or any(k in km for k in km_mono):
        return True
    return False

def detect_dialogue_gender(zh_text: str = '', km_text: str = '') -> str:
    role = detect_dialogue_role(zh_text, km_text)
    if role in ['female', 'child']:
        return 'female'
    return 'male'

def call_ai_llm_translate(texts: List[str], genre: str = 'auto') -> Optional[List[str]]:
    """
    Translates using Gemini 1.5 Flash or GPT-4o-mini if API key is provided.
    Prompt dynamically adapts to genre:
    - Ancient: authentic Khmer royal court vocabulary.
    - Modern: natural conversational daily Khmer without royal terms.
    """
    gemini_key = os.environ.get('GEMINI_API_KEY')
    openai_key = os.environ.get('OPENAI_API_KEY')

    if genre == 'auto':
        genre = detect_drama_genre(texts)

    if genre == 'ancient':
        style_instruction = (
            "This is an Ancient/Period/Historical/Palace/Wuxia drama scene (ឈុតបុរាណ/រាជវាំង). "
            "You MUST use authentic, elegant Khmer royal court terminology (ព្រះករុណា, ព្រះមហាក្សត្រ, ទូលបង្គំ, ម្ចាស់ក្សត្រី, ព្រះអង្គ, មេទ័ព, សមរភូមិ, រាជបញ្ជា, ព្រះរាជសារ)."
        )
    else:
        style_instruction = (
            "This is a Modern Urban/Romance/CEO/Family drama scene (ឈុតសម័យ/ទីក្រុង/ស្នេហា). "
            "You MUST use natural modern spoken Khmer (លោកប្រធាន, ថៅកែ, ប៉ា, ម៉ាក់, ប្តី, ប្រពន្ធ, បង, អូន, អ្នកគ្រប់គ្រង). "
            "NEVER use royal terms like ព្រះករុណា, ព្រះមហាក្សត្រ, or ទូលបង្គំ!"
        )

    # 1. Try Gemini 1.5 Flash
    if gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
            prompt = (
                f"You are a master Chinese-to-Khmer drama translator. {style_instruction}\n"
                f"Translate each numbered line of Chinese dialogue into natural Khmer:\n"
                + "\n".join([f"{i+1}. {t}" for i, t in enumerate(texts)])
                + "\nOutput ONLY the translated Khmer lines numbered in exact order, nothing else."
            )
            payload = json.dumps({
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 2048}
            }).encode('utf-8')
            req = urllib.request.Request(url, data=payload, headers={'Content-Type': 'application/json'})
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                text_out = data['candidates'][0]['content']['parts'][0]['text']
                lines = [re.sub(r'^\d+[\.\:\、\)\s]+', '', l).strip() for l in text_out.strip().split('\n') if l.strip()]
                if len(lines) == len(texts):
                    return lines
        except Exception as e:
            print(f"[LLM Gemini Error] {e}", flush=True)

    # 2. Try GPT-4o-mini
    if openai_key:
        try:
            url = "https://api.openai.com/v1/chat/completions"
            prompt = (
                f"You are a master Chinese-to-Khmer drama translator. {style_instruction}\n"
                f"Translate each numbered line of Chinese dialogue into natural Khmer:\n"
                + "\n".join([f"{i+1}. {t}" for i, t in enumerate(texts)])
                + "\nOutput ONLY the translated Khmer lines numbered in exact order, nothing else."
            )
            payload = json.dumps({
                "model": "gpt-4o-mini",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2
            }).encode('utf-8')
            req = urllib.request.Request(url, data=payload, headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {openai_key}'})
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                text_out = data['choices'][0]['message']['content']
                lines = [re.sub(r'^\d+[\.\:\、\)\s]+', '', l).strip() for l in text_out.strip().split('\n') if l.strip()]
                if len(lines) == len(texts):
                    return lines
        except Exception as e:
            print(f"[LLM GPT Error] {e}", flush=True)

    return None

def translate_single_query(text: str, source_lang: str = 'zh-CN', target_lang: str = 'km', genre: str = 'auto') -> str:
    """Translates text with dynamic genre dictionary adaptation (ancient vs modern)."""
    if not text or not text.strip():
        return ''
    text_clean = text.strip()

    if genre == 'auto':
        genre = detect_drama_genre(text_clean)

    active_dict = ANCIENT_PALACE_TERMS if genre == 'ancient' else MODERN_DRAMA_TERMS

    # Check exact dictionary match
    if text_clean in active_dict:
        return active_dict[text_clean]

    # Check partial dictionary matches
    for zh_phrase, km_phrase in active_dict.items():
        if zh_phrase == text_clean:
            return km_phrase

    encoded = urllib.parse.quote(text_clean)
    urls = [
        f"https://translate.googleapis.com/translate_a/single?client=gtx&sl={source_lang}&tl={target_lang}&dt=t&q={encoded}",
        f"https://clients5.google.com/translate_a/t?client=dict-chrome-ex&sl={source_lang}&tl={target_lang}&q={encoded}"
    ]
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

    for url in urls:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=5) as resp:
                raw_resp = resp.read().decode('utf-8')
                data = json.loads(raw_resp)
                translated_chunks = []
                if isinstance(data, list) and len(data) > 0:
                    if isinstance(data[0], list):
                        for part in data[0]:
                            if part and len(part) > 0 and part[0]:
                                translated_chunks.append(part[0])
                    elif isinstance(data[0], str):
                        translated_chunks.append(data[0])
                result = ''.join(translated_chunks)
                if result and any('\u1780' <= c <= '\u17FF' for c in result):
                    for zh, km in active_dict.items():
                        if zh in text_clean and km not in result:
                            result = result.replace(zh, km)
                    if genre == 'modern':
                        for pat, rep in MODERN_FLUENT_REPLACEMENTS:
                            result = re.sub(pat, rep, result)
                    return result.strip()
        except Exception:
            pass

    # Contextual dictionary fallback
    temp_text = text_clean
    for zh, km in sorted(active_dict.items(), key=lambda x: len(x[0]), reverse=True):
        if zh in temp_text:
            temp_text = temp_text.replace(zh, f" {km} ")

    cleaned_khmer = ' '.join([w for w in temp_text.split() if any('\u1780' <= c <= '\u17FF' for c in w)])
    if cleaned_khmer:
        return cleaned_khmer

    return "រឿងភាគចិនពិសេស បកប្រែជាភាសាខ្មែរ នាគហ្សង AI"

def parse_srt(srt_content: str) -> List[Dict[str, Any]]:
    cues = []
    normalized = srt_content.replace('\r\n', '\n').replace('\r', '\n')
    blocks = re.split(r'\n\s*\n', normalized.strip())

    for b in blocks:
        lines = [l.strip() for l in b.split('\n') if l.strip()]
        if len(lines) >= 2:
            time_line_idx = 1 if '-->' in lines[1] else 0
            if time_line_idx < len(lines) and '-->' in lines[time_line_idx]:
                time_line = lines[time_line_idx]
                text_lines = lines[time_line_idx + 1:]
                text = ' '.join(text_lines)
                parts = time_line.split('-->')
                start_str = parts[0].strip()
                end_str = parts[1].strip()

                def _ts_to_sec(ts: str) -> float:
                    try:
                        s = ts.strip().replace(',', '.')
                        p = s.split(':')
                        if len(p) == 3:
                            return float(p[0]) * 3600 + float(p[1]) * 60 + float(p[2])
                        elif len(p) == 2:
                            return float(p[0]) * 60 + float(p[1])
                        return float(s)
                    except Exception:
                        return 0.0

                cues.append({
                    'index': len(cues) + 1,
                    'start_time': start_str,
                    'end_time': end_str,
                    'start': _ts_to_sec(start_str),
                    'end': _ts_to_sec(end_str),
                    'text': text
                })
    return cues

def format_srt(cues: List[Dict[str, Any]], use_km: bool = True) -> str:
    blocks = []
    for i, c in enumerate(cues):
        idx = c.get('index', i + 1)
        s = c.get('start_time', '00:00:00,000')
        e = c.get('end_time', '00:00:00,000')
        txt = c.get('text_km' if use_km else 'text', '')
        blocks.append(f"{idx}\n{s} --> {e}\n{txt}\n")
    return "\n".join(blocks)

def translate_batch_texts(texts: List[str], chunk_size: int = 15, genre: str = 'auto') -> List[str]:
    if not texts:
        return []

    if genre == 'auto':
        genre = detect_drama_genre(texts)

    # 1. Try Gemini 1.5 Flash / GPT-4o-mini if configured
    llm_res = call_ai_llm_translate(texts, genre=genre)
    if llm_res and len(llm_res) == len(texts):
        return llm_res

    # 2. Fast Parallel Batch Translation with genre dictionary adaptation
    chunks = []
    for i in range(0, len(texts), chunk_size):
        chunks.append(texts[i:i + chunk_size])

    results = [None] * len(chunks)
    active_dict = ANCIENT_PALACE_TERMS if genre == 'ancient' else MODERN_DRAMA_TERMS

    def _trans_chunk(c_idx, c_lines):
        joined = '\n'.join(c_lines)
        encoded = urllib.parse.quote(joined)
        urls = [
            f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=zh-CN&tl=km&dt=t&q={encoded}",
            f"https://clients5.google.com/translate_a/t?client=dict-chrome-ex&sl=zh-CN&tl=km&q={encoded}"
        ]
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        for url in urls:
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=8) as resp:
                    raw = resp.read().decode('utf-8')
                    data = json.loads(raw)
                    translated_full = ""
                    if isinstance(data, list) and len(data) > 0:
                        if isinstance(data[0], list):
                            for p in data[0]:
                                if p and len(p) > 0 and p[0]:
                                    translated_full += p[0]
                        elif isinstance(data[0], str):
                            translated_full = data[0]
                    if translated_full:
                        lines_out = translated_full.split('\n')
                        if len(lines_out) == len(c_lines):
                            return c_idx, lines_out
                        elif len(lines_out) > 0:
                            out = []
                            for idx_l, orig_l in enumerate(c_lines):
                                if idx_l < len(lines_out):
                                    out.append(lines_out[idx_l])
                                else:
                                    out.append(translate_single_query(orig_l, genre=genre))
                            return c_idx, out
            except Exception:
                pass
        return c_idx, [translate_single_query(l, genre=genre) for l in c_lines]

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
        futures = [executor.submit(_trans_chunk, i, c) for i, c in enumerate(chunks)]
        for f in concurrent.futures.as_completed(futures):
            try:
                c_idx, c_res = f.result()
                results[c_idx] = c_res
            except Exception:
                pass

    all_lines = []
    for chunk_res in results:
        if chunk_res:
            all_lines.extend(chunk_res)

    cleaned = []
    for idx, raw_km in enumerate(all_lines[:len(texts)]):
        line = (raw_km or '').strip()
        if genre == 'modern':
            for pat, rep in MODERN_FLUENT_REPLACEMENTS:
                line = re.sub(pat, rep, line)
        cleaned.append(line)

    while len(cleaned) < len(texts):
        cleaned.append(translate_single_query(texts[len(cleaned)], genre=genre))
    return cleaned

def translate_srt(srt_content: str, progress_callback=None) -> Tuple[str, List[Dict[str, Any]]]:
    cues = parse_srt(srt_content)
    if not cues:
        return "", []

    raw_texts = [c.get('text', '').strip() for c in cues]
    genre = detect_drama_genre(raw_texts)
    translated_lines = translate_batch_texts(raw_texts, genre=genre)

    for i, cue in enumerate(cues):
        orig = raw_texts[i]
        km = translated_lines[i] if i < len(translated_lines) else translate_single_query(orig, genre=genre)
        km = re.sub(r'\s*[\(（\[【]?\s*(?:Hero\s*Male|Heroine\s*Female|Hero|Heroine|Master|Elder|Child|Boy|Girl|Doctor|Boss|Admin|Narrator)\s*[\)）\]】]?', '', km, flags=re.IGNORECASE).strip()
        cue['text_km'] = km
        clean_km = re.sub(r'[\(（\[【\)）\]】“”"\'「」]', '', km).strip()
        cue['text_km_clean'] = clean_km or km
        cue['is_inner_monologue'] = cue.get('is_inner_monologue', False) or detect_is_inner_monologue(orig, km)
        role = detect_dialogue_role(orig, km)
        cue['role'] = role
        cue['gender'] = 'female' if role == 'female' else 'male'
        cue['voice'] = role

    if progress_callback:
        progress_callback(100, cues[-1] if cues else None)
    translated_srt = format_srt(cues, use_km=True)
    return translated_srt, cues

def translate_cues_with_diarization(cues: List[Dict[str, Any]], progress_callback=None) -> Tuple[str, List[Dict[str, Any]]]:
    if not cues:
        return "", []

    raw_texts = [c.get('text', '').strip() for c in cues]
    genre = detect_drama_genre(raw_texts)
    print(f"[Translator] Detected Drama Genre: {genre.upper()} ({len(raw_texts)} cues)", flush=True)
    translated_lines = translate_batch_texts(raw_texts, genre=genre)

    for i, cue in enumerate(cues):
        orig = raw_texts[i]
        km = translated_lines[i] if i < len(translated_lines) else translate_single_query(orig, genre=genre)
        km = re.sub(r'\s*[\(（\[【]?\s*(?:Hero\s*Male|Heroine\s*Female|Hero|Heroine|Master|Elder|Child|Boy|Girl|Doctor|Boss|Admin|Narrator)\s*[\)）\]】]?', '', km, flags=re.IGNORECASE).strip()
        cue['text_km'] = km
        clean_km = re.sub(r'[\(（\[【\)）\]】“”"\'「」]', '', km).strip()
        cue['text_km_clean'] = clean_km or km
        cue['is_inner_monologue'] = cue.get('is_inner_monologue', False) or detect_is_inner_monologue(orig, km)
        pitch = cue.get('pitch_hz')
        role = cue.get('acoustic_role') or detect_dialogue_role(orig, km, pitch_hz=pitch)
        cue['role'] = role
        cue['gender'] = 'female' if role in ['female', 'child'] else 'male'
        cue['voice'] = role

    try:
        from .diarization_engine import auto_assign_cues_to_voice_profiles
        cues = auto_assign_cues_to_voice_profiles(cues)
    except Exception as _e_dia:
        print(f"[Diarization Note] {_e_dia}", flush=True)
        for idx in range(len(cues)):
            cur = cues[idx]
            cur_role = cur.get('role', 'male')
            if idx > 0 and cues[idx - 1].get('role') == cur_role:
                cur['pitch_offset'] = 3 if (idx % 2 == 1) else -2
            else:
                cur['pitch_offset'] = 0

    if progress_callback:
        progress_callback(100, cues[-1] if cues else None)

    translated_srt = format_srt(cues, use_km=True)
    return translated_srt, cues
