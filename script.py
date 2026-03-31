import os
import pandas as pd
import re
from unidecode import unidecode

try:
    from underthesea import word_tokenize
    USE_UNDERTHESEA = True
except ImportError:
    USE_UNDERTHESEA = False
    print("⚠️ Cảnh báo: Chưa cài underthesea. Cài đặt bằng: pip install underthesea")
    print("   Đang sử dụng phương pháp tách từ cơ bản...\n")


def format_yaml_block(text, base_indent=6):
    """
    Trả về chuỗi YAML block scalar (|) để giữ nguyên xuống dòng và markdown.
    base_indent: số lượng khoảng trắng lùi đầu dòng cho nội dung block.
    """
    if not isinstance(text, str):
        text = str(text)

    text = text.strip()
    pad = ' ' * base_indent
    lines = text.split('\n')
    indented = '\n'.join(pad + line for line in lines)
    return '|\n' + indented + '\n'


def create_rule_description(question):
    """Tạo mô tả cho rule"""
    question = question.strip().replace(':', ' -')
    if question.endswith('?'):
        return f"Trả lời {question[:-1]}"
    return f"Trả lời về {question}"


def generate_rasa_files(excel_file, output_dir='output'):

    excel_data = pd.ExcelFile(excel_file)

    nlu_dir    = os.path.join(output_dir, 'nlu')
    rules_dir  = os.path.join(output_dir, 'rules')
    domain_dir = os.path.join(output_dir, 'domain')
    os.makedirs(nlu_dir,    exist_ok=True)
    os.makedirs(rules_dir,  exist_ok=True)
    os.makedirs(domain_dir, exist_ok=True)

    total_questions = 0

    for sheet_name in excel_data.sheet_names:
        print(f"\n📄 Đang xử lý sheet: {sheet_name}")

        df = pd.read_excel(excel_file, sheet_name=sheet_name, header=1)

        sheet_slug = unidecode(sheet_name.lower())
        sheet_slug = sheet_slug.replace(' ', '_').replace('-', '_')
        sheet_slug = re.sub(r'[^a-z0-9_]', '', sheet_slug)

        if len(df.columns) < 3:
            print(f"  ⚠️ Bỏ qua sheet '{sheet_name}' (không đủ cột, chỉ có {len(df.columns)} cột)")
            continue

        col_question = df.columns[1]
        col_answer   = df.columns[2]

        nlu_content    = 'version: "3.1"\n\nnlu:\n'
        rules_content  = 'version: "3.1"\n\nrules:\n'
        domain_intents  = []
        domain_responses = {}

        counter = 1

        for idx, row in df.iterrows():
            question = row[col_question]
            answer   = row[col_answer]

            if pd.isna(question) or pd.isna(answer):
                continue

            question = str(question).strip()
            answer   = str(answer).strip()

            if not question or not answer:
                continue

            intent_name = f"{sheet_slug}_{counter}"
            counter += 1
            total_questions += 1

            domain_intents.append(intent_name)

            # NLU
            nlu_content += f'- intent: {intent_name}\n'
            nlu_content += f'  examples: |\n'
            nlu_content += f'    - {question}\n\n'

            # Rules
            rule_desc = create_rule_description(question)
            rules_content += f'- rule: {rule_desc}\n'
            rules_content += f'  steps:\n'
            rules_content += f'  - intent: {intent_name}\n'
            rules_content += f'  - action: utter_{intent_name}\n\n'

            domain_responses[f'utter_{intent_name}'] = answer

        # Domain
        domain_content  = "version: '3.1'\n\n"
        domain_content += "intents:\n"
        for intent in domain_intents:
            domain_content += f"- {intent}\n"

        domain_content += "\nresponses:\n"
        for response_name, response_text in domain_responses.items():
            # Dùng block scalar để giữ xuống dòng và markdown
            block = format_yaml_block(response_text, base_indent=6)
            domain_content += f"  {response_name}:\n"
            domain_content += f"  - text: {block}"

        # Ghi file
        nlu_path    = os.path.join(nlu_dir,    f'{sheet_slug}.yml')
        rules_path  = os.path.join(rules_dir,  f'{sheet_slug}.yml')
        domain_path = os.path.join(domain_dir, f'{sheet_slug}.yml')

        with open(nlu_path,    'w', encoding='utf-8') as f: f.write(nlu_content)
        with open(rules_path,  'w', encoding='utf-8') as f: f.write(rules_content)
        with open(domain_path, 'w', encoding='utf-8') as f: f.write(domain_content)

        print(f"  ✓ nlu/{sheet_slug}.yml  |  rules/{sheet_slug}.yml  |  domain/{sheet_slug}.yml  ({counter-1} câu)")

    print(f"\n✅ Hoàn thành! Đã xử lý {total_questions} câu hỏi/trả lời từ {len(excel_data.sheet_names)} sheet")
    print(f"📁 Kết quả lưu tại: {os.path.abspath(output_dir)}/")


if __name__ == "__main__":
    excel_file = r"C:\Users\Admin\OneDrive - THCS Thọ Vinh\Desktop\NCKH\Tuần 1+2\Đội 19.xlsx"
    try:
        generate_rasa_files(excel_file, output_dir='rasa_config')
    except FileNotFoundError:
        print(f"❌ Không tìm thấy file: {excel_file}")
    except Exception as e:
        print(f"❌ Lỗi: {e}")
        import traceback
        traceback.print_exc()