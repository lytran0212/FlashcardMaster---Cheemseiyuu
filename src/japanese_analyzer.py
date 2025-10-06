#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Japanese Analyzer Module - Công cụ phân tích tiếng Nhật
Chuyển đổi kanji thành romaji và gán màu sắc cho các loại từ khác nhau
Thêm chức năng chuyển đổi kanji sang âm Hán Việt
"""

import sys
import re
from typing import List, Dict, Any, Optional, Tuple, Union

# Biến theo dõi trạng thái thư viện
LIBRARIES_AVAILABLE = {
    'pykakasi': False,
    'fugashi': False,
    'ipadic': False,
    'jamdict': False,
    'jaconv': False
}

# Bảng ánh xạ kanji sang âm Hán Việt cho các kanji phổ biến
# Nạp từ file JSON nếu có, hoặc sử dụng bảng mặc định
import os
import json

try:
    # Thử tìm file hanviet.json ở thư mục hiện tại và thư mục cha
    script_dir = os.path.dirname(os.path.abspath(__file__))
    possible_paths = [
        os.path.join(script_dir, 'hanviet.json'),  # Cùng thư mục với script
        os.path.join(os.path.dirname(script_dir), 'hanviet.json'),  # Thư mục cha
        'hanviet.json'  # Thư mục làm việc hiện tại
    ]

    hanviet_map = None
    for path in possible_paths:
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    hanviet_map = json.load(f)
                print(f"Đã nạp bảng âm Hán Việt từ {path}, có {len(hanviet_map)} ký tự")
                break
            except Exception as e:
                print(f"Lỗi khi đọc {path}: {e}")

    # Nếu không tìm thấy hoặc lỗi khi đọc file, sử dụng bảng mặc định
    if not hanviet_map:
        print("Sử dụng bảng âm Hán Việt mặc định")
        KANJI_TO_SINO_VIETNAMESE = {
            # Số
            '一': 'NHẤT', '二': 'NHỊ', '三': 'TAM', '四': 'TỨ', '五': 'NGŨ', 
            '六': 'LỤC', '七': 'THẤT', '八': 'BÁT', '九': 'CỬU', '十': 'THẬP',
            '百': 'BÁCH', '千': 'THIÊN', '万': 'VẠN', '億': 'ỨC',
            
            # Thời gian
            '年': 'NIÊN', '月': 'NGUYỆT', '日': 'NHẬT', '時': 'THỜI', '分': 'PHÂN', 
            '秒': 'MIỂU', '週': 'CHU', '朝': 'TRIÊU', '昼': 'TRÚ', '夜': 'DẠ',
            '今': 'KIM', '昨': 'TẠC', '明': 'MINH', '毎': 'MỖI',
            
            # Phương hướng
            '東': 'ĐÔNG', '西': 'TÂY', '南': 'NAM', '北': 'BẮC', '中': 'TRUNG',
            '左': 'TẢ', '右': 'HỮU', '上': 'THƯỢNG', '下': 'HẠ', '前': 'TIỀN', 
            '後': 'HẬU', '内': 'NỘI', '外': 'NGOẠI',
            
            # Con người & cơ thể
            '人': 'NHÂN', '子': 'TỬ', '女': 'NỮ', '男': 'NAM', '父': 'PHỤ', 
            '母': 'MẪU', '家': 'GIA', '目': 'MỤC', '口': 'KHẨU', '手': 'THỦ', 
            '足': 'TÚC', '耳': 'NHĨ', '心': 'TÂM', '体': 'THỂ', '頭': 'ĐẦU',
            '顔': 'NHAN', '力': 'LỰC', '友': 'HỮU', '達': 'ĐẠT',
            
            # Động từ phổ biến
            '行': 'HÀNH', '来': 'LAI', '見': 'KIẾN', '聞': 'VĂN', '食': 'THỰC', 
            '飲': 'ẨM', '寝': 'TẨM', '話': 'THOẠI', '読': 'ĐỘC', '書': 'THƯ', 
            '学': 'HỌC', '思': 'TƯ', '考': 'KHẢO', '作': 'TÁC', '買': 'MÃI',
            '売': 'MẠI', '使': 'SỬ', '歩': 'BỘ', '走': 'TẨU', '休': 'HƯU',
            '死': 'TỬ', '生': 'SINH', '住': 'TRÚ', '帰': 'QUY', '開': 'KHAI',
            '閉': 'BẾ', '出': 'XUẤT', '入': 'NHẬP', '乗': 'THỪA',
            
            # Tính từ phổ biến
            '大': 'ĐẠI', '小': 'TIỂU', '高': 'CAO', '低': 'ĐÊ', '新': 'TÂN', 
            '古': 'CỔ', '長': 'TRƯỜNG', '短': 'ĐOẢN', '美': 'MỸ', '醜': 'XÚ',
            '良': 'LƯƠNG', '悪': 'ÁC', '早': 'TẢO', '遅': 'TRÌ', '強': 'CƯỜNG', 
            '弱': 'NHƯỢC', '多': 'ĐA', '少': 'THIỂU', '厚': 'HẬU', '薄': 'BẠC',
            
            # Danh từ phổ biến
            '水': 'THỦY', '火': 'HỎA', '風': 'PHONG', '山': 'SƠN', '川': 'XUYÊN', 
            '土': 'THỔ', '石': 'THẠCH', '空': 'KHÔNG', '雨': 'VŨ', '雪': 'TUYẾT',
            '花': 'HOA', '木': 'MỘC', '草': 'THẢO', '森': 'SÂM', '海': 'HẢI',
            '川': 'XUYÊN', '島': 'ĐẢO', '国': 'QUỐC', '地': 'ĐỊA', '場': 'TRƯỜNG',
            '所': 'SỞ', '物': 'VẬT', '金': 'KIM', '銀': 'NGÂN', '道': 'ĐẠO',
            '車': 'XA', '船': 'THUYỀN', '駅': 'DỊCH', '町': 'ĐINH', '店': 'ĐIẾM',
            '学': 'HỌC', '校': 'HIỆU', '文': 'VĂN', '字': 'TỰ', '本': 'BẢN', 
            '帳': 'TRƯỚNG', '雑': 'TẠP', '誌': 'CHÍ', '映': 'ẢNH', '画': 'HỌA',
            '音': 'ÂM', '楽': 'NHẠC', '歌': 'CA', '電': 'ĐIỆN', '話': 'THOẠI',
            '語': 'NGỮ', '英': 'ANH', '和': 'HÒA', '食': 'THỰC', '事': 'SỰ',
            '仕': 'SĨ', '事': 'SỰ', '会': 'HỘI', '社': 'XÃ', '員': 'VIÊN',
            '医': 'Y', '者': 'GIẢ', '病': 'BỆNH', '院': 'VIỆN', '薬': 'DƯỢC',
            
            # Trợ từ và liên từ
            '之': 'CHI', '也': 'DÃ', '而': 'NHI', '為': 'VỊ', '乎': 'HỒ', 
            '以': 'DĨ', '与': 'DỮ', '否': 'PHỦ'
        }
    else:
        KANJI_TO_SINO_VIETNAMESE = hanviet_map

except Exception as e:
    print(f"Lỗi khi khởi tạo bảng âm Hán Việt: {e}")
    # Fallback nếu có lỗi
    KANJI_TO_SINO_VIETNAMESE = {
        '一': 'NHẤT', '二': 'NHỊ', '三': 'TAM', '日': 'NHẬT', '月': 'NGUYỆT',
        '年': 'NIÊN', '人': 'NHÂN', '大': 'ĐẠI', '小': 'TIỂU', '山': 'SƠN',
        '川': 'XUYÊN', '水': 'THỦY', '火': 'HỎA', '土': 'THỔ', '金': 'KIM',
        '木': 'MỘC', '東': 'ĐÔNG', '西': 'TÂY', '南': 'NAM', '北': 'BẮC',
        '中': 'TRUNG', '上': 'THƯỢNG', '下': 'HẠ', '口': 'KHẨU', '手': 'THỦ',
        '足': 'TÚC', '目': 'MỤC', '耳': 'NHĨ', '心': 'TÂM', '思': 'TƯ',
        '見': 'KIẾN', '行': 'HÀNH', '言': 'NGÔN', '語': 'NGỮ', '文': 'VĂN',
        '友': 'HỮU', '有': 'HỮU', '映': 'ẢNH', '画': 'HỌA', '昨': 'TẠC'
    }

# Các biến chứa module sau khi import
kks = None
tagger = None
jmd = None

# Hàm để cài đặt thư viện bị thiếu
def install_missing_libraries():
    """Cài đặt các thư viện bị thiếu sử dụng pip"""
    import subprocess
    import sys
    import importlib
    
    required_libraries = ['pykakasi', 'fugashi', 'ipadic', 'jaconv']
    
    try:
        print("Đang kiểm tra và cài đặt các thư viện bị thiếu...")
        
        # Trước tiên kiểm tra xem thư viện nào còn thiếu
        missing_libraries = []
        for lib in required_libraries:
            try:
                importlib.import_module(lib)
                print(f"Thư viện {lib} đã được cài đặt")
            except ImportError:
                missing_libraries.append(lib)
                print(f"Thư viện {lib} chưa được cài đặt - sẽ cài đặt")
        
        if not missing_libraries:
            print("Tất cả thư viện cần thiết đã được cài đặt!")
            return True
        
        # Nâng cấp pip nếu cần
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
        except Exception as e:
            print(f"Lỗi khi nâng cấp pip: {e}")
            # Tiếp tục ngay cả khi không nâng cấp được pip
        
        # Cài đặt từng thư viện bị thiếu
        for lib in missing_libraries:
            try:
                print(f"Đang cài đặt {lib}...")
                if lib == 'ipadic':
                    # ipadic cần cài đặt với unidic-lite để sử dụng với fugashi
                    subprocess.check_call([sys.executable, "-m", "pip", "install", "ipadic", "unidic-lite"])
                else:
                    subprocess.check_call([sys.executable, "-m", "pip", "install", lib])
                print(f"Đã cài đặt {lib} thành công")
                
                # Kiểm tra lại sau khi cài đặt
                try:
                    importlib.import_module(lib)
                    print(f"Đã import {lib} thành công sau khi cài đặt")
                except ImportError as e:
                    print(f"Không thể import {lib} sau khi cài đặt: {e}")
            except subprocess.CalledProcessError as e:
                print(f"Lỗi khi cài đặt {lib}: {e}")
                # Thử phương thức khác nếu cần
                try:
                    print(f"Thử cài đặt {lib} với --user flag...")
                    subprocess.check_call([sys.executable, "-m", "pip", "install", "--user", lib])
                    print(f"Đã cài đặt {lib} thành công với --user flag")
                except Exception as e2:
                    print(f"Không thể cài đặt {lib} với --user flag: {e2}")
        
        # Cài đặt hoàn tất, xác nhận các thư viện đã cài
        success = True
        for lib in missing_libraries:
            try:
                importlib.import_module(lib)
                print(f"Thư viện {lib} đã được cài đặt và sẵn sàng sử dụng")
            except ImportError:
                print(f"Không thể import {lib} sau khi cài đặt - có thể cần khởi động lại ứng dụng")
                success = False
        
        return success
    except Exception as e:
        print(f"Lỗi không xác định khi cài đặt thư viện: {e}")
        return False

# Thử import từng thư viện một và khởi tạo các đối tượng cần thiết
def load_japanese_libraries(force_reload=False):
    """Tải các thư viện phân tích tiếng Nhật, cài đặt nếu cần"""
    global kks, tagger, jmd, LIBRARIES_AVAILABLE
    
    # Nếu tất cả các thư viện chính đã được tải, trả về ngay lập tức
    if (LIBRARIES_AVAILABLE['pykakasi'] and LIBRARIES_AVAILABLE['fugashi'] 
        and LIBRARIES_AVAILABLE['ipadic'] and not force_reload):
        return True
    
    # Cố gắng import pykakasi
    try:
        import pykakasi
        LIBRARIES_AVAILABLE['pykakasi'] = True
        print("Đã import pykakasi thành công")
        
        # Khởi tạo pykakasi
        try:
            kks = pykakasi.kakasi()
            print("Đã khởi tạo pykakasi thành công")
        except Exception as e:
            print(f"Lỗi khi khởi tạo pykakasi: {e}")
            kks = None
    except ImportError as e:
        print(f"Không thể import pykakasi: {e}")
        kks = None
        LIBRARIES_AVAILABLE['pykakasi'] = False
    
    # Cố gắng import fugashi và ipadic
    try:
        import fugashi
        import ipadic
        LIBRARIES_AVAILABLE['fugashi'] = True
        LIBRARIES_AVAILABLE['ipadic'] = True
        print("Đã import fugashi và ipadic thành công")
        
        # Khởi tạo fugashi tagger
        try:
            tagger = fugashi.Tagger()
            print("Đã khởi tạo fugashi Tagger thành công")
        except Exception as e:
            print(f"Lỗi khi khởi tạo fugashi Tagger: {e}")
            tagger = None
    except ImportError as e:
        print(f"Không thể import fugashi/ipadic: {e}")
        tagger = None
        LIBRARIES_AVAILABLE['fugashi'] = False
        LIBRARIES_AVAILABLE['ipadic'] = False
    
    # Cố gắng import jaconv
    try:
        import jaconv
        LIBRARIES_AVAILABLE['jaconv'] = True
        print("Đã import jaconv thành công")
    except ImportError as e:
        print(f"Không thể import jaconv: {e}")
        LIBRARIES_AVAILABLE['jaconv'] = False
    
    # Cố gắng import jamdict (tùy chọn)
    try:
        from jamdict import Jamdict
        LIBRARIES_AVAILABLE['jamdict'] = True
        print("Đã import jamdict thành công")
        
        # Khởi tạo jamdict
        try:
            jmd = Jamdict()
            print("Đã khởi tạo Jamdict thành công")
        except Exception as e:
            print(f"Lỗi khi khởi tạo Jamdict: {e}")
            jmd = None
    except ImportError as e:
        print(f"Không thể import jamdict: {e}")
        jmd = None
        LIBRARIES_AVAILABLE['jamdict'] = False
    
    # Kiểm tra xem có cần cài đặt thư viện thiếu không
    missing_libs = not all([LIBRARIES_AVAILABLE['pykakasi'], 
                           LIBRARIES_AVAILABLE['fugashi'], 
                           LIBRARIES_AVAILABLE['ipadic'],
                           LIBRARIES_AVAILABLE['jaconv']])
    
    if missing_libs:
        print("Phát hiện thiếu thư viện cần thiết.")
        success = install_missing_libraries()
        if success:
            # Tải lại các thư viện sau khi cài đặt
            return load_japanese_libraries(force_reload=True)
    
    return True

# Tải các thư viện ngay khi import module
load_japanese_libraries()
    
# Hàm xác định loại từ
def determine_word_type(pos_tag: str) -> str:
    """Xác định loại từ dựa trên thẻ POS (Part of Speech)"""
    if pos_tag.startswith('動詞'):  # Động từ
        return 'VERB'
    elif pos_tag.startswith('名詞'):  # Danh từ
        return 'NOUN'
    elif pos_tag.startswith('形容詞') or pos_tag.startswith('形容動詞'):  # Tính từ
        return 'ADJECTIVE'
    elif pos_tag.startswith('助詞'):  # Trợ từ
        return 'PARTICLE'
    elif pos_tag.startswith('副詞'):  # Trạng từ
        return 'ADVERB'
    elif pos_tag.startswith('接続詞'):  # Liên từ
        return 'CONJUNCTION'
    elif pos_tag.startswith('感動詞'):  # Thán từ
        return 'INTERJECTION'
    elif pos_tag.startswith('連体詞'):  # Định hình từ
        return 'DETERMINER'
    elif pos_tag.startswith('助動詞'):  # Trợ động từ
        return 'AUXILIARY'
    else:
        return 'OTHER'

def get_word_color(word_type: str) -> str:
    """Trả về màu HTML cho loại từ"""
    if word_type == 'VERB':
        return 'blue'
    elif word_type == 'NOUN':
        return 'green'
    elif word_type == 'ADJECTIVE':
        return 'red'
    elif word_type == 'PARTICLE':
        return 'purple'
    elif word_type == 'ADVERB':
        return 'orange'
    elif word_type == 'CONJUNCTION':
        return 'brown'
    elif word_type == 'DETERMINER':
        return 'teal'
    elif word_type == 'INTERJECTION':
        return 'pink'
    elif word_type == 'AUXILIARY':
        return 'navy'
    else:
        return 'black'
        
def kanji_to_sino_vietnamese(char: str) -> str:
    """Chuyển đổi một ký tự kanji sang âm Hán Việt"""
    # In ra để debug
    if char in KANJI_TO_SINO_VIETNAMESE:
        return KANJI_TO_SINO_VIETNAMESE[char]
    else:
        # In thông tin debug khi không tìm thấy ký tự
        print(f"Không tìm thấy Hán Việt cho ký tự: '{char}' (Unicode: {hex(ord(char))}), len={len(KANJI_TO_SINO_VIETNAMESE)} keys")
        return char

def get_sino_vietnamese(text: str) -> str:
    """Chuyển đổi văn bản kanji sang âm Hán Việt, giữ nguyên các ký tự không phải kanji
    
    Ví dụ: "昨日、ダットさんと映画を見に行きました。"
    Kết quả: "TẠC NHẬT 、 ダットさんと ẢNH HỌA を KIẾN に HÀNH きました 。"
    """
    if not text:
        return ""
    
    result = []
    # Thêm thông tin debugging
    print(f"Bắt đầu chuyển đổi văn bản dài {len(text)} ký tự")
    
    for char in text:
        # Mở rộng khoảng nhận dạng kanji, bao gồm cả CJK Extensions
        is_kanji = ('\u4e00' <= char <= '\u9fff' or  # CJK Unified Ideographs
                   '\u3400' <= char <= '\u4dbf' or  # CJK Unified Ideographs Extension A
                   '\uf900' <= char <= '\ufaff')    # CJK Compatibility Ideographs
        
        if is_kanji:  # Nếu là kanji
            hanviet = KANJI_TO_SINO_VIETNAMESE.get(char)
            if hanviet:
                result.append(hanviet)
            else:
                # In debug nếu không tìm thấy
                print(f"Không tìm thấy Hán Việt: {char} (Unicode: {hex(ord(char))})")
                result.append(char)
        else:
            result.append(char)
    
    # Kết hợp lại, thêm khoảng trắng giữa các ký tự kanji đã chuyển thành Hán Việt
    processed_text = ""
    i = 0
    while i < len(result):
        # Nếu là ký tự Hán Việt (chữ HOA)
        if result[i].isupper() and i < len(result) - 1:
            # Tìm chuỗi chữ HOA liên tiếp (Hán Việt)
            hanviet_word = result[i]
            j = i + 1
            while j < len(result) and result[j].isupper():
                hanviet_word += " " + result[j]
                j += 1
            processed_text += hanviet_word + " "
            i = j
        else:
            processed_text += result[i]
            i += 1
            
    return processed_text

def analyze_japanese(text: str) -> List[Dict[str, Any]]:
    """
    Phân tích và phiên âm văn bản tiếng Nhật
    Trả về mảng các từ đã phân tích với kanji, kana, romaji và loại từ
    """
    if not text:
        return []
    
    # Kiểm tra nếu các thư viện thiếu và thử cài đặt
    if not all([LIBRARIES_AVAILABLE['pykakasi'], LIBRARIES_AVAILABLE['fugashi'], LIBRARIES_AVAILABLE['ipadic']]):
        print("Phát hiện thiếu thư viện cho việc phân tích tiếng Nhật. Đang thử cài đặt...")
        load_japanese_libraries(force_reload=True)
        
        # Nếu vẫn không thể tải được các thư viện cần thiết
        if not LIBRARIES_AVAILABLE['pykakasi']:
            import tkinter.messagebox as mb
            mb.showinfo("Information", 
                       "Could not analyze Japanese text. Please install required libraries: pip install pykakasi fugashi ipadic jaconv")
            return []
    
    # Đảm bảo mã luôn chạy được kể cả khi thiếu thư viện
    words = []
        
    # Sử dụng pykakasi nếu có
    if kks:
        try:
            # Mới: Gán loại từ dựa trên mẫu ký tự đơn giản
            result = kks.convert(text)
            
            for item in result:
                original = item['orig']
                word = {
                    'kanji': original,
                    'kana': item['hira'],
                    'romaji': item['hepburn'],
                    'type': 'UNKNOWN'
                }
                
                # Phân loại từ dựa trên mẫu chữ cái đơn giản
                if re.search(r'[は|が|を|に|で|と|も|や|か|の|へ]', original) and len(original) == 1:
                    word['type'] = 'PARTICLE'
                elif re.search(r'[あ-ん]{2,}$', original) and not re.search(r'[いく]$', original):
                    word['type'] = 'NOUN'
                elif re.search(r'[いく]$', original):
                    word['type'] = 'VERB'
                elif re.search(r'[なたい]$', original):
                    word['type'] = 'ADJECTIVE'
                elif original in ['こう', 'そう', 'ああ', 'どう']:
                    word['type'] = 'ADVERB'
                elif original in ['もう', 'まだ', 'とても', 'かなり']:
                    word['type'] = 'ADVERB'
                elif re.search(r'[\?\!？！]$', original):
                    word['type'] = 'INTERJECTION'
                else:
                    # Mặc định cho một số trường hợp đặc biệt thường gặp
                    if len(original) >= 2 and re.search(r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]', original):
                        word['type'] = 'NOUN'  # Từ có kanji thường là danh từ
                
                words.append(word)
            
            return words
            
        except Exception as e:
            print(f"Lỗi khi phân tích với pykakasi: {e}")
            # Tiếp tục xuống phương pháp dự phòng nếu pykakasi gặp lỗi
    
    # Nếu tagger có sẵn, sử dụng fugashi để phân tích chi tiết hơn
    if tagger:
        try:
            words = []
            nodes = tagger(text)
            
            for node in nodes:
                # Bỏ qua khoảng trắng và ký tự đặc biệt
                if node.surface.strip() == '' or all(c in '　,.。、!?！？' for c in node.surface):
                    continue
                    
                # Tạo đối tượng từ
                word = {}
                
                # Từ gốc (có thể là kanji hoặc kana)
                word['kanji'] = node.surface
                
                # Kana (hiragana)
                # Kiểm tra xem có cần chuyển đổi không
                # Mở rộng khoảng nhận dạng kanji, bao gồm cả CJK Extensions
                if re.search(r'[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]', node.surface):  # Kiểm tra có kanji không
                    word['kana'] = node.feature.kana
                else:
                    word['kana'] = node.surface
                    
                # Romaji
                if kks:
                    # Sử dụng pykakasi để chuyển đổi sang romaji
                    result = kks.convert(node.surface)
                    romaji = ' '.join([item['hepburn'] for item in result])
                    word['romaji'] = romaji
                else:
                                    # Sử dụng jaconv làm phương pháp dự phòng nếu có
                    try:
                        import jaconv
                        romaji = jaconv.kana2alphabet(word['kana'])
                        word['romaji'] = romaji
                    except ImportError:
                        print("Thư viện jaconv không khả dụng")
                        word['romaji'] = word['kana']  # Nếu không chuyển đổi được
                    except Exception as e:
                        print(f"Lỗi khi chuyển đổi kana sang romaji: {e}")
                        word['romaji'] = word['kana']  # Nếu không chuyển đổi được
                
                # Loại từ
                pos = node.feature.pos
                word['type'] = determine_word_type(pos)
                word['pos'] = pos  # Lưu POS tag đầy đủ
                
                words.append(word)
            
            return words
            
        except Exception as e:
            print(f"Lỗi khi phân tích với fugashi: {e}")
            # Tiếp tục với phương pháp dự phòng dưới đây nếu cần
    
    # Trường hợp cuối cùng: không có thư viện nào hoạt động
    # Tách từng ký tự thành mỗi từ riêng biệt (không chính xác nhưng là giải pháp dự phòng)
    if not words:
        print("Không có thư viện phân tích nào hoạt động, sử dụng phương pháp dự phòng")
        for char in text:
            if char.strip() and not char in '　,.。、!?！？':
                words.append({
                    'kanji': char,
                    'kana': char,
                    'romaji': char,
                    'type': 'UNKNOWN'
                })
    
    return words

def get_colored_romaji_ansi(text: str) -> str:
    """Trả về romaji với màu ANSI trong terminal"""
    if not text:
        return ""
        
    words = analyze_japanese(text)
    if not words:
        return text
        
    result = []
    for word in words:
        word_type = word.get('type', 'OTHER')
        romaji = word.get('romaji', '')
        
        # Mã ANSI cho màu
        color_code = '0'  # Mặc định: đen
        if word_type == 'VERB':
            color_code = '34'  # Xanh dương
        elif word_type == 'NOUN':
            color_code = '32'  # Xanh lá
        elif word_type == 'ADJECTIVE':
            color_code = '31'  # Đỏ
        elif word_type == 'PARTICLE':
            color_code = '35'  # Tím
        
        colored_text = f"\033[{color_code}m{romaji}\033[0m"
        result.append(colored_text)
    
    return ' '.join(result)

def get_colored_romaji_html(text: str) -> str:
    """Trả về romaji định dạng HTML với màu sắc"""
    if not text:
        return ""
        
    words = analyze_japanese(text)
    if not words:
        return text
        
    result = []
    for word in words:
        word_type = word.get('type', 'OTHER')
        romaji = word.get('romaji', '')
        color = get_word_color(word_type)
        
        colored_text = f'<span style="color: {color};">{romaji}</span>'
        result.append(colored_text)
    
    return ' '.join(result)

def get_colored_pairs_html(text: str) -> str:
    """Trả về cặp kanji-romaji định dạng HTML với màu sắc, ở dạng bảng đối chiếu"""
    if not text:
        return ""
        
    words = analyze_japanese(text)
    if not words:
        return text
        
    result = ['<table style="border-collapse: collapse; width: 100%;">']
    result.append('<tr><th style="border: 1px solid #ddd; padding: 8px;">Kanji/Kana</th><th style="border: 1px solid #ddd; padding: 8px;">Romaji</th><th style="border: 1px solid #ddd; padding: 8px;">Type</th></tr>')
    
    for word in words:
        word_type = word.get('type', 'OTHER')
        kanji = word.get('kanji', '')
        kana = word.get('kana', '')
        romaji = word.get('romaji', '')
        color = get_word_color(word_type)
        
        result.append('<tr>')
        if kanji == kana:
            result.append(f'<td style="border: 1px solid #ddd; padding: 8px; color: {color};">{kanji}</td>')
        else:
            result.append(f'<td style="border: 1px solid #ddd; padding: 8px; color: {color};">{kanji} ({kana})</td>')
        result.append(f'<td style="border: 1px solid #ddd; padding: 8px; color: {color};">{romaji}</td>')
        result.append(f'<td style="border: 1px solid #ddd; padding: 8px;">{word_type}</td>')
        result.append('</tr>')
    
    result.append('</table>')
    return ''.join(result)

def convert_to_sino_vietnamese(text: str) -> str:
    """Chuyển đổi văn bản kanji sang âm Hán Việt"""
    result = []
    for char in text:
        # Mở rộng khoảng nhận dạng kanji, bao gồm cả CJK Extensions
        is_kanji = ('\u4e00' <= char <= '\u9fff' or  # CJK Unified Ideographs
                   '\u3400' <= char <= '\u4dbf' or  # CJK Unified Ideographs Extension A
                   '\uf900' <= char <= '\ufaff')    # CJK Compatibility Ideographs
        
        if is_kanji:
            hanviet = KANJI_TO_SINO_VIETNAMESE.get(char)
            if hanviet:
                result.append(hanviet)
            else:
                # In thông tin debug nếu không tìm thấy
                print(f"Không tìm thấy Hán Việt trong hàm convert_to_sino_vietnamese: {char} (Unicode: {hex(ord(char))})")
                result.append(char)
        else:
            result.append(char)
    return ' '.join(result)

# Tên hàm cũ - giữ lại để đảm bảo tương thích ngược
def get_sino_vietnamese(text: str) -> str:
    """Chuyển đổi văn bản kanji sang âm Hán Việt - Alias cho hàm convert_to_sino_vietnamese"""
    return convert_to_sino_vietnamese(text)

# Thêm hàm in danh sách kanji và âm Hán Việt để debug
def print_hanviet_dictionary():
    """In ra danh sách tất cả các cặp kanji-hanviet trong từ điển"""
    try:
        print(f"\n==== Từ điển Hán-Việt ({len(KANJI_TO_SINO_VIETNAMESE)} mục) ====")
        # In ra 10 mục đầu tiên và 10 mục cuối cùng để kiểm tra
        items = list(KANJI_TO_SINO_VIETNAMESE.items())
        
        print("\n10 mục đầu tiên:")
        for i, (kanji, hanviet) in enumerate(items[:10]):
            print(f"{i+1}. {kanji} -> {hanviet} (Unicode: {hex(ord(kanji))})")
            
        print("\n10 mục cuối cùng:")
        for i, (kanji, hanviet) in enumerate(items[-10:]):
            print(f"{len(items)-9+i}. {kanji} -> {hanviet} (Unicode: {hex(ord(kanji))})")
    except Exception as e:
        print(f"Lỗi khi in từ điển Hán-Việt: {e}")
        
    return "Hoàn thành in từ điển"

def get_parallel_text_html(text: str) -> str:
    """Trả về văn bản song song kanji-romaji với màu sắc"""
    if not text:
        return ""
        
    words = analyze_japanese(text)
    if not words:
        return text
        
    kanji_result = []
    romaji_result = []
    
    for word in words:
        word_type = word.get('type', 'OTHER')
        kanji = word.get('kanji', '')
        romaji = word.get('romaji', '')
        color = get_word_color(word_type)
        
        kanji_result.append(f'<span style="color: {color};">{kanji}</span>')
        romaji_result.append(f'<span style="color: {color};">{romaji}</span>')
    
    return f'<div>{" ".join(kanji_result)}</div><div>{" ".join(romaji_result)}</div>'

def get_word_definitions(text: str) -> List[Dict[str, Any]]:
    """Trả về định nghĩa cho các từ nếu từ điển sẵn sàng"""
    if not text or not jmd:
        return []
        
    result = []
    words = analyze_japanese(text)
    
    for word in words:
        kanji = word.get('kanji', '')
        if not kanji:
            continue
            
        try:
            # Tìm kiếm từ trong từ điển
            lookup_result = jmd.lookup(kanji)
            if lookup_result and lookup_result.entries:
                for entry in lookup_result.entries:
                    definitions = []
                    for sense in entry.senses:
                        definitions.extend(sense.gloss)
                    
                    result.append({
                        'word': kanji,
                        'definitions': definitions
                    })
        except Exception as e:
            print(f"Lỗi khi tra cứu từ '{kanji}': {e}")
    
    return result

def format_definitions_html(text: str) -> str:
    """Định dạng HTML cho các định nghĩa"""
    definitions = get_word_definitions(text)
    if not definitions:
        return ""
        
    result = ['<div style="margin-top: 10px;"><h3>Định nghĩa:</h3><ul>']
    for definition in definitions:
        word = definition.get('word', '')
        defs = definition.get('definitions', [])
        if word and defs:
            result.append(f'<li><strong>{word}</strong>: {", ".join(defs)}</li>')
    
    result.append('</ul></div>')
    return ''.join(result)

# Hàm kiểm tra nếu chạy trực tiếp
if __name__ == "__main__":
    # Test với một số ví dụ tiếng Nhật
    test_texts = [
        "こんにちは、元気ですか？",
        "私は日本語を勉強しています。",
        "昨日は雨でした。"
    ]
    
    for text in test_texts:
        print(f"\n原文 (Nguyên văn): {text}")
        print(f"Romaji có màu (ANSI): {get_colored_romaji_ansi(text)}")
        print("Phân tích từ:")
        
        words = analyze_japanese(text)
        for word in words:
            print(f"  {word['kanji']} [{word['kana']}] - {word['romaji']} ({word['type']})")