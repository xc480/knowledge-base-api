import io
from pypdf import PdfReader
from docx import Document as DocxDocument

def extract_text_from_file(file_bytes: bytes, filename: str) -> str:
    text = ""
    # 获取文件后缀名，并转成小写（比如 PDF 变成 pdf）
    ext = filename.split(".")[-1].lower()
    try:
        # --- 处理 PDF 文件 ---
        if ext == "pdf":
            # 将二进制数据包装成文件流，交给 PdfReader 处理
            reader = PdfReader(io.BytesIO(file_bytes))
            # 遍历每一页
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        # --- 处理 Word 文件 ---
        elif ext in ["docx", "doc"]:
            # 交给 DocxDocument 处理
            doc = DocxDocument(io.BytesIO(file_bytes))
            # 遍历每一个段落
            for para in doc.paragraphs:
                para_text = para.text.strip()
                if para_text:  # 只有段落有文字才追加
                    text += para.text + "\n"
        # --- 拦截不支持的文件 ---
        else:
            raise ValueError("暂不支持该文件格式，请上传 PDF 或 Word (.docx)")
    except Exception as e:
        # 如果解析过程中出错，抛出运行时异常，交给上层路由去捕获
        raise RuntimeError(f"文件解析失败: {str(e)}")

    # 数据清洗：把文本按行拆分，去掉每一行两端的空白，并过滤掉完全空白的行，最后再拼起来
    cleaned_text = "\n".join([line.strip() for line in text.split("\n") if line.strip()])

    return cleaned_text