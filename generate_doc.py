import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

def create_document():
    doc = docx.Document()
    
    # Page setup
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        
    # Styles config
    styles = doc.styles
    
    # Configure Normal style
    style_normal = styles['Normal']
    style_normal.font.name = 'Calibri'
    style_normal.font.size = Pt(11)
    style_normal.font.color.rgb = RGBColor(0x33, 0x33, 0x33) # Off-black
    style_normal.paragraph_format.line_spacing = 1.15
    style_normal.paragraph_format.space_after = Pt(6)

    # Colors
    NAVY = RGBColor(0x1B, 0x36, 0x5D)
    STEEL = RGBColor(0x2C, 0x5E, 0x8A)
    CHARCOAL = RGBColor(0x59, 0x59, 0x59)
    HEX_NAVY = "1B365D"
    HEX_LIGHT_GRAY = "F2F4F7"
    HEX_BORDER = "CCCCCC"
    HEX_CALLOUT_BORDER = "2C5E8A"
    HEX_CALLOUT_BG = "F7F9FB"
    HEX_CODE_BG = "F5F5F5"

    def add_title(text, subtitle=None):
        # Top space
        p_space = doc.add_paragraph()
        p_space.paragraph_format.space_before = Pt(36)
        
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(12)
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(26)
        run.font.bold = True
        run.font.color.rgb = NAVY
        
        if subtitle:
            p2 = doc.add_paragraph()
            p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p2.paragraph_format.space_after = Pt(48)
            run2 = p2.add_run(subtitle)
            run2.font.name = 'Calibri'
            run2.font.size = Pt(16)
            run2.font.italic = True
            run2.font.color.rgb = STEEL
            
        doc.add_page_break()

    def add_heading_1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(18)
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(18)
        run.font.bold = True
        run.font.color.rgb = NAVY
        return p

    def add_heading_2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = STEEL
        return p

    def add_heading_3(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.italic = True
        run.font.color.rgb = CHARCOAL
        return p

    def add_paragraph(text, bold_prefix=None, space_after=6, italic=False):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = 1.15
        
        if bold_prefix:
            run_pre = p.add_run(bold_prefix)
            run_pre.font.name = 'Calibri'
            run_pre.font.bold = True
            
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.italic = italic
        return p

    def add_bullet(text, bold_prefix=None, level=0):
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.left_indent = Inches(0.25 * (level + 1))
        
        if bold_prefix:
            run_pre = p.add_run(bold_prefix)
            run_pre.font.name = 'Calibri'
            run_pre.font.bold = True
            
        run = p.add_run(text)
        run.font.name = 'Calibri'
        return p

    def add_numbered(num_str, text, bold_prefix=None):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.left_indent = Inches(0.25)
        
        run_num = p.add_run(num_str + " ")
        run_num.font.name = 'Calibri'
        run_num.font.bold = True
        run_num.font.color.rgb = STEEL
        
        if bold_prefix:
            run_pre = p.add_run(bold_prefix)
            run_pre.font.name = 'Calibri'
            run_pre.font.bold = True
            
        run = p.add_run(text)
        run.font.name = 'Calibri'
        return p

    def set_cell_shading(cell, color_hex):
        shading_xml = f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>'
        cell._tc.get_or_add_tcPr().append(parse_xml(shading_xml))

    def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
        tcPr = cell._tc.get_or_add_tcPr()
        tcMar = OxmlElement('w:tcMar')
        for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
            node = OxmlElement(f'w:{m}')
            node.set(qn('w:w'), str(val))
            node.set(qn('w:type'), 'dxa')
            tcMar.append(node)
        tcPr.append(tcMar)

    def set_table_borders(table, color="D3D3D3", sz="4", val="single"):
        tblPr = table._tbl.tblPr
        borders_xml = f'''
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:left w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:right w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
            <w:insideV w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>
        </w:tblBorders>
        '''
        tblPr.append(parse_xml(borders_xml))

    def create_styled_table(headers, rows, col_widths=None):
        table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        
        # Style header row
        hdr_cells = table.rows[0].cells
        for i, header_text in enumerate(headers):
            hdr_cells[i].text = header_text
            set_cell_shading(hdr_cells[i], HEX_NAVY)
            set_cell_margins(hdr_cells[i], top=120, bottom=120, left=150, right=150)
            
            # Format text in header
            p = hdr_cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            for run in p.runs:
                run.font.name = 'Calibri'
                run.font.bold = True
                run.font.size = Pt(10)
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                
        # Style data rows
        for r_idx, row_data in enumerate(rows):
            row_cells = table.rows[r_idx + 1].cells
            bg_color = HEX_LIGHT_GRAY if r_idx % 2 == 1 else "FFFFFF"
            for c_idx, val in enumerate(row_data):
                row_cells[c_idx].text = str(val)
                set_cell_shading(row_cells[c_idx], bg_color)
                set_cell_margins(row_cells[c_idx], top=100, bottom=100, left=150, right=150)
                
                # Format text
                p = row_cells[c_idx].paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                for run in p.runs:
                    run.font.name = 'Calibri'
                    run.font.size = Pt(9.5)
                    
        # Apply borders
        set_table_borders(table, color=HEX_BORDER)
        
        # Set widths if specified
        if col_widths:
            for i, width in enumerate(col_widths):
                for row in table.rows:
                    row.cells[i].width = Inches(width)
                    
        doc.add_paragraph().paragraph_format.space_after = Pt(6) # Spacing after table

    def add_callout(text, title="LƯU Ý"):
        table = doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.rows[0].cells[0]
        
        set_cell_shading(cell, HEX_CALLOUT_BG)
        set_cell_margins(cell, top=140, bottom=140, left=200, right=200)
        
        # Add left thick border and clear other borders
        tblPr = table._tbl.tblPr
        borders_xml = f'''
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="none"/>
            <w:left w:val="single" w:sz="24" w:space="0" w:color="{HEX_CALLOUT_BORDER}"/>
            <w:bottom w:val="none"/>
            <w:right w:val="none"/>
            <w:insideH w:val="none"/>
            <w:insideV w:val="none"/>
        </w:tblBorders>
        '''
        tblPr.append(parse_xml(borders_xml))
        
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(2)
        run_title = p.add_run(f"★ {title}: ")
        run_title.font.name = 'Calibri'
        run_title.font.bold = True
        run_title.font.size = Pt(10)
        run_title.font.color.rgb = STEEL
        
        run_text = p.add_run(text)
        run_text.font.name = 'Calibri'
        run_text.font.italic = True
        run_text.font.size = Pt(10)
        
        # Empty space after callout table
        doc.add_paragraph().paragraph_format.space_after = Pt(6)

    def add_code_block(code_text):
        table = doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.rows[0].cells[0]
        
        set_cell_shading(cell, HEX_CODE_BG)
        set_cell_margins(cell, top=100, bottom=100, left=150, right=150)
        
        tblPr = table._tbl.tblPr
        borders_xml = f'''
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>
            <w:left w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>
            <w:bottom w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>
            <w:right w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>
        </w:tblBorders>
        '''
        tblPr.append(parse_xml(borders_xml))
        
        # Inside the code cell
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        
        # Replace newlines and add run
        run = p.add_run(code_text.strip())
        run.font.name = 'Courier New'
        run.font.size = Pt(8.5)
        run.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
        
        doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # ----------------------------------------------------
    # GENERATE CONTENT
    # ----------------------------------------------------
    
    # Cover Page / Document Title
    add_title(
        "TÀI LIỆU PHÂN TÍCH VÀ HƯỚNG DẪN KỸ THUẬT\nTÍCH HỢP FORESCOUT EYEXTEND CONNECT VỚI HEADWIND MDM (HMDM)",
        "Xây dựng giải pháp giám sát an ninh di động toàn diện và tự động hóa thực thi chính sách tuân thủ thiết bị Android"
    )

    # Chapter 1
    add_heading_1("Chương 1: Tổng quan về Forescout eyeExtend Connect Module")
    add_paragraph("Forescout eyeExtend Connect (trước đây được gọi là Connect Plugin) là một module tích hợp linh hoạt và mạnh mẽ của giải pháp bảo mật Forescout CounterACT. Module này đóng vai trò như một cầu nối vạn năng, cho phép Forescout dễ dàng tương tác và chia sẻ thông tin hai chiều với các hệ thống quản lý, bảo mật và vận hành CNTT của bên thứ ba (như MDM/EMM, SIEM, ITSM, Firewall, EDR) thông qua các giao thức giao tiếp tiêu chuẩn, đặc biệt là RESTful API, Webhooks và Scripting (Python).")
    
    add_heading_2("1.1. Kiến trúc hoạt động của Connect Plugin")
    add_paragraph("Connect Plugin hoạt động dựa trên cơ chế hướng sự kiện và hướng chính sách. Thay vì cần phát triển mã nguồn đóng trong nhân của CounterACT, Connect cho phép quản trị viên hoặc các đối tác phát triển các ứng dụng độc lập (Connect Apps) được đóng gói dưới dạng tệp tin nén (.zip). Khi ứng dụng này được nhập (import) vào Forescout, hệ thống sẽ tự động sinh ra giao diện cấu hình, cơ sở dữ liệu lưu trữ tạm thời và cơ chế định kỳ chạy các kịch bản thực thi.")
    
    add_bullet("Hệ thống Forescout CounterACT giữ vai trò điều phối chính sách (Policy Engine), phát hiện thiết bị trên mạng và đưa ra các quyết định hành động.")
    add_bullet("Connect Plugin đóng vai trò môi giới chuyển dịch yêu cầu: Nó tiếp nhận thông tin từ Forescout, đóng gói dữ liệu và gọi API phù hợp tới hệ thống đích (ví dụ: HMDM). Ngược lại, nó nhận kết quả trả về từ API và phân dịch thành các thuộc tính máy chủ để Forescout xử lý.")
    add_bullet("Môi trường thực thi kịch bản (Execution Engine): Hỗ trợ chạy các file kịch bản Python 3 trực tiếp trên Appliance của Forescout, có khả năng truy cập thư viện chuẩn và xử lý JSON, HTTP nâng cao.")

    add_heading_2("1.2. Các thành phần chính trong một Connect App")
    add_paragraph("Một ứng dụng eyeExtend Connect hoàn chỉnh luôn bao gồm các cấu trúc tệp tin cấu hình và thư mục mã nguồn cốt lõi sau:")
    
    add_numbered("1.", "Tệp cấu hình hệ thống (system.conf):", "Định nghĩa giao diện người dùng hiển thị trên giao diện điều khiển Forescout Console (Option > Connect). Tệp tin này mô tả các tham số kết nối bắt buộc như địa chỉ máy chủ (URL), thông tin đăng nhập (Username, Password mã hóa), khoảng thời gian làm mới khóa token ủy quyền (Authorization Refresh Interval) và việc phân chia Focal Appliance (thiết bị CounterACT chịu trách nhiệm thực thi giao tiếp).")
    add_numbered("2.", "Tệp cấu hình thuộc tính (property.conf):", "Được định dạng bằng JSON để định nghĩa toàn bộ bản đồ tích hợp. Tệp này bao gồm:")
    add_bullet("Groups: Nhóm logic hiển thị các thuộc tính trên Forescout Console.", level=1)
    add_bullet("Properties: Định nghĩa các thuộc tính máy chủ (Host Properties) sẽ được thu thập từ hệ thống đích. Mỗi thuộc tính có kiểu dữ liệu riêng (string, integer, boolean, composite list), cơ chế tự động phân giải (resolvable), và sự phụ thuộc vào các thuộc tính khác (ví dụ: phụ thuộc vào IP của thiết bị).", level=1)
    add_bullet("Actions: Định nghĩa các hành động thực thi điều khiển (Control Actions) mà quản trị viên có thể kích hoạt thủ công hoặc tự động hóa thông qua chính sách trên Forescout. Mỗi hành động có thể yêu cầu các tham số đầu vào (ví dụ: nội dung tin nhắn gửi đi, ID cấu hình mới).", level=1)
    add_bullet("Scripts: Ánh xạ trực tiếp từng chức năng (Test, Authorization, Resolve, Actions) với các tệp kịch bản Python tương ứng trong gói zip.", level=1)
    add_numbered("3.", "Các kịch bản thực thi Python (.py):", "Các đoạn mã Python độc lập thực thi logic nghiệp vụ. Khi có sự kiện cần phân giải thuộc tính hoặc thực thi hành động, Forescout sẽ khởi chạy tiến trình Python và truyền các tham số thông qua một biến toàn cục có tên 'params'. Kết quả thực thi sau đó được lưu vào một biến dict có tên 'response' để gửi ngược về lõi Forescout.")

    add_callout(
        "Tất cả các kịch bản Python chạy trong môi trường Forescout eyeExtend Connect đều chạy dưới quyền hạn cô lập của tài khoản hệ thống không có đặc quyền (sandbox). Tránh sử dụng các lệnh gọi hệ điều hành trực tiếp như subprocess hoặc os.system trừ khi thực sự cần thiết, và luôn sử dụng thư viện tiêu chuẩn như urllib thay vì cài đặt thêm thư viện bên ngoài để đảm bảo tính tương thích và bảo mật.",
        "QUY TẮC PHÁT TRIỂN PYTHON TRÊN CONNECT"
    )

    # Chapter 2
    add_heading_1("Chương 2: Tổng quan về Headwind Mobile Device Management (HMDM)")
    add_paragraph("Headwind Mobile Device Management (HMDM) là một nền tảng quản lý thiết bị di động (Mobile Device Management) mã nguồn mở mạnh mẽ, được thiết kế chuyên biệt cho hệ điều hành Android. HMDM cung cấp giải pháp toàn diện cho phép các doanh nghiệp và tổ chức cấu hình, giám sát, theo dõi vị trí, phân phối ứng dụng và bảo vệ các thiết bị di động thuộc sở hữu của doanh nghiệp hoặc thiết bị cá nhân tham gia vào mạng lưới nội bộ (BYOD - Bring Your Own Device).")
    
    add_heading_2("2.1. Kiến trúc quản lý của Headwind MDM")
    add_paragraph("Kiến trúc của Headwind MDM bao gồm hai phần chính hoạt động phối hợp chặt chẽ:")
    
    add_bullet("HMDM Web Console (Server-side): Được xây dựng trên nền tảng Java (Tomcat) và cơ sở dữ liệu PostgreSQL. Server này chịu trách nhiệm cung cấp giao diện quản trị đồ họa web, lưu trữ cơ sở dữ liệu thiết bị, quản lý các tập tin ứng dụng (.apk), định nghĩa các cấu hình (Configurations) và cung cấp hệ thống REST API phong phú phục vụ cho việc tích hợp với bên thứ ba.")
    add_bullet("HMDM Launcher (Client-side): Là một ứng dụng Android đặc quyền (thường được thiết lập làm màn hình chính - Launcher mặc định và chạy dưới chế độ Device Owner). Launcher này liên tục kết nối với máy chủ HMDM qua giao thức HTTPS và WebSockets để đồng bộ hóa cấu hình, cài đặt ứng dụng âm thầm, thu thập trạng thái phần cứng và thực thi các mệnh lệnh từ xa.")

    add_heading_2("2.2. Các tính năng cốt lõi của Headwind MDM")
    create_styled_table(
        ["Tính năng", "Mô tả chi tiết", "Khả năng tương tác qua API"],
        [
            ["Quản lý cấu hình (Configuration)", "Thiết lập hồ sơ chính sách cho thiết bị bao gồm ứng dụng được phép chạy, giao diện màn hình nền, độ sáng, Wi-Fi, quyền hạn hạn chế người dùng.", "Có thể đọc danh sách và gán cấu hình mới cho thiết bị từ xa qua API."],
            ["Phân phối ứng dụng (App Deployment)", "Tự động cài đặt, cập nhật hoặc gỡ bỏ ứng dụng Android (.apk) mà không cần sự can thiệp của người dùng cuối.", "Theo dõi danh sách ứng dụng đã cài đặt trên từng thiết bị."],
            ["Giám sát thiết bị (Device Monitoring)", "Thu thập thông tin phần cứng theo thời gian thực bao gồm: Mức pin, dung lượng bộ nhớ, địa chỉ IP (mạng ngoài/mạng trong), phiên bản Android, số Serial, nhà sản xuất, chip xử lý (CPU).", "Cung cấp đầy đủ qua API plugin Device Info."],
            ["Chế độ Kiosk (Kiosk Mode)", "Khóa thiết bị Android chỉ cho phép chạy một hoặc một nhóm ứng dụng chỉ định, ngăn chặn truy cập vào phần cài đặt hệ thống.", "Cho phép thay đổi trạng thái cấu hình để bật/tắt Kiosk mode."],
            ["Nhóm thiết bị (Device Grouping)", "Phân loại thiết bị thành các nhóm logic (như Sales, IT, Warehouse, Quarantine) để áp đặt chính sách hàng loạt.", "Hỗ trợ thêm, xóa và chuyển đổi nhóm cho thiết bị qua API."],
            ["Tin nhắn đẩy (Push Messaging)", "Hệ thống tin nhắn khẩn cấp gửi từ quản trị viên trực tiếp xuất hiện trên màn hình khóa hoặc màn hình chính của thiết bị Android.", "Thực hiện gửi tin nhắn tức thời qua API plugin Messaging."]
        ],
        [1.8, 3.7, 1.5]
    )

    # Chapter 3
    add_heading_1("Chương 3: Lý do và Ý nghĩa tích hợp (Why Integration?)")
    add_paragraph("Trong kỷ nguyên làm việc hiện đại, việc sử dụng các thiết bị di động Android (máy tính bảng, máy kiểm kho PDA, điện thoại thông minh công vụ) truy cập vào hạ tầng mạng doanh nghiệp ngày càng phổ biến. Tuy nhiên, các thiết bị này tiềm ẩn nhiều rủi ro an ninh nghiêm trọng. Việc tích hợp Forescout eyeExtend Connect với Headwind MDM mang lại những giá trị an ninh vượt trội nhờ sự kết hợp giữa khả năng kiểm soát mạng của Forescout và khả năng quản lý thiết bị đầu cuối sâu sắc của HMDM.")

    add_heading_2("3.1. Những thách thức khi hoạt động độc lập")
    add_bullet("Forescout CounterACT: Mặc dù phát hiện rất nhanh thiết bị kết nối vào mạng dựa trên traffic, ARP, DHCP, nhưng Forescout không thể đi sâu vào bên trong thiết bị Android để kiểm tra mã serial phần cứng, danh sách ứng dụng đã cài đặt, hay thiết bị đó đã được đăng ký quản lý bởi tổ chức hay chưa. Thiết bị di động đối với Forescout thường chỉ hiện diện dưới dạng một địa chỉ IP/MAC không rõ chi tiết phần mềm.")
    add_bullet("Headwind MDM: Nắm giữ toàn bộ trạng thái chi tiết của thiết bị Android, nhưng lại thiếu khả năng kiểm soát truy cập mạng (Network Access Control - NAC). Nếu một thiết bị trong HMDM bị nhiễm mã độc hoặc bị người dùng gỡ cài đặt các cấu hình an toàn, HMDM không thể ra lệnh ngắt kết nối Wi-Fi hay đưa thiết bị vào vùng cách ly VLAN ở tầng mạng.")

    add_heading_2("3.2. Lợi ích khi tích hợp Forescout và HMDM")
    add_paragraph("Sự kết hợp giữa hai giải pháp tạo nên một vòng lặp bảo mật tự động khép kín (Closed-Loop Security) với các lợi ích cụ thể:")
    
    add_numbered("1.", "Giám sát toàn diện (Unified Visibility):", "Forescout tự động truy vấn thông tin từ HMDM bằng địa chỉ IP của thiết bị đầu cuối đang kết nối mạng. Toàn bộ các thông tin định danh sâu như số Serial phần cứng, phiên bản Android, nhóm đăng ký, các ứng dụng đã cài đặt trên điện thoại và Configuration ID hiện tại sẽ được đồng bộ trực tiếp vào cơ sở dữ liệu của Forescout.")
    add_numbered("2.", "Phát hiện không tuân thủ chính sách (Compliance Detection):", "Quản trị viên có thể thiết lập các chính sách trên Forescout để kiểm tra tính tuân thủ của thiết bị di động. Ví dụ:")
    add_bullet("Thiết bị chưa được đăng ký trên HMDM (không có thông tin trả về).", level=1)
    add_bullet("Thiết bị cài đặt các phần mềm bị cấm (như VPN lậu, phần mềm gián điệp, game không được phép).", level=1)
    add_bullet("Thiết bị chạy phiên bản hệ điều hành Android quá cũ, chứa nhiều lỗ hổng bảo mật nghiêm trọng.", level=1)
    add_bullet("Thiết bị nằm sai nhóm quy định hoặc gán sai cấu hình bảo mật.", level=1)
    add_numbered("3.", "Tự động phản ứng và thực thi (Automated Remediation):", "Khi phát hiện thiết bị không tuân thủ chính sách, Forescout có thể tự động ra lệnh thực thi hành động điều khiển thông qua API của HMDM:")
    add_bullet("Cảnh báo người dùng: Tự động gửi một tin nhắn cảnh báo hiển thị trực tiếp lên màn hình thiết bị yêu cầu người dùng gỡ bỏ ứng dụng độc hại hoặc cập nhật hệ thống.", level=1)
    add_bullet("Thay đổi cấu hình bảo mật (Change Configuration): Tự động chuyển đổi thiết bị sang một cấu hình bị giới hạn (ví dụ: Kiosk Mode chỉ chạy ứng dụng an toàn) để ngăn chặn rủi ro.", level=1)
    add_bullet("Cách ly trên MDM (Change Group): Đưa thiết bị vào nhóm 'Quarantine' trên HMDM để tự động thu hồi các quyền truy cập ứng dụng doanh nghiệp và tài liệu nội bộ.", level=1)
    add_bullet("Cách ly ở tầng mạng: Forescout kết hợp đổi VLAN hoặc chặn truy cập Internet của thiết bị đó trên Switch/Wireless Controller tương ứng.", level=1)

    # Chapter 4
    add_heading_1("Chương 4: Phân tích chi tiết ứng dụng hmdm_connect")
    add_paragraph("Ứng dụng `hmdm_connect` là một Connect App được thiết kế để tích hợp Forescout với Headwind MDM. Dưới đây là phân tích chi tiết cấu trúc thư mục, các tệp cấu hình và mã nguồn thực thi của ứng dụng này.")

    add_heading_2("4.1. Cấu trúc thư mục của ứng dụng hmdm_connect")
    add_paragraph("Thư mục của ứng dụng bao gồm các thành phần sau:")
    add_bullet("system.conf: Định nghĩa các tham số kết nối đến server Headwind MDM.")
    add_bullet("property.conf: Định nghĩa các thuộc tính thiết bị thu thập từ HMDM và các hành động thực thi.")
    add_bullet("hmdm_authorization.py: Kịch bản xác thực định kỳ lấy JWT token.")
    add_bullet("hmdm_resolve.py: Kịch bản phân giải thuộc tính thiết bị theo IP.")
    add_bullet("hmdm_push_send.py: Hành động gửi tin nhắn đến thiết bị cụ thể.")
    add_bullet("hmdm_push_send_group.py: Hành động gửi tin nhắn đến một nhóm thiết bị.")
    add_bullet("hmdm_device_change_config.py: Hành động thay đổi Configuration của thiết bị.")
    add_bullet("hmdm_device_change_group.py: Hành động thay đổi Nhóm (Group) của thiết bị.")
    add_bullet("hmdm_test.py: Kịch bản kiểm tra kết nối từ Forescout tới HMDM server.")

    add_heading_2("4.2. Phân tích chi tiết tệp system.conf")
    add_paragraph("Tệp tin system.conf định cấu hình giao diện kết nối giữa Forescout Appliance và HMDM. Hệ thống yêu cầu 3 trường thông tin nhập liệu cơ bản:")
    add_bullet("connect_hmdm_url (Server URL): Địa chỉ truy cập REST API của máy chủ Headwind MDM (Ví dụ: http://10.10.10.200:8080).")
    add_bullet("connect_hmdm_username (Username): Tài khoản quản trị viên HMDM dùng để gọi API.")
    add_bullet("connect_hmdm_password (Password): Mật khẩu quản trị viên (được mã hóa bảo mật dạng 'encrypted').")
    add_bullet("Interval (Chu kỳ làm mới xác thực): Đặt mặc định là 4 phút để tự động chạy lại kịch bản hmdm_authorization.py lấy token mới.")

    add_heading_2("4.3. Phân tích chi tiết tệp property.conf")
    add_paragraph("Tệp tin này đóng vai trò bản đồ định tuyến, kết nối các thuộc tính và hành động của Forescout với các kịch bản Python cụ thể.")
    
    add_heading_3("4.3.1. Danh sách Thuộc tính (Properties) được định nghĩa:")
    create_styled_table(
        ["Tên thuộc tính (Tag)", "Nhãn hiển thị (Label)", "Kiểu dữ liệu", "Mô tả"],
        [
            ["connect_hmdm_device_number", "HMDM Device Number", "string", "Mã số định danh duy nhất của thiết bị trong HMDM"],
            ["connect_hmdm_model", "HMDM Phone Model", "string", "Tên dòng máy/mẫu điện thoại Android"],
            ["connect_hmdm_android_version", "HMDM Android Version", "string", "Phiên bản hệ điều hành Android hiện tại"],
            ["connect_hmdm_group", "HMDM Group Name", "string", "Tên các nhóm thiết bị mà thiết bị này thuộc về"],
            ["connect_hmdm_apps", "HMDM Installed Apps", "composite list", "Danh sách tất cả tên ứng dụng được cài đặt trên thiết bị"],
            ["connect_hmdm_serial", "HMDM Serial Number", "string", "Số Serial phần cứng của thiết bị Android"],
            ["connect_hmdm_cpu", "HMDM CPU", "string", "Kiến trúc chip xử lý của thiết bị"],
            ["connect_hmdm_config", "HMDM Configuration Name", "string", "Tên cấu hình hiện tại đang được gán cho thiết bị"]
        ],
        [2.3, 1.8, 1.2, 2.2]
    )

    add_heading_3("4.3.2. Danh sách Hành động (Actions) được định nghĩa:")
    create_styled_table(
        ["Tên hành động", "Nhãn hiển thị", "Tham số yêu cầu", "Mô tả hành động"],
        [
            ["connect_hmdm_push_send", "HMDM Send Message", "connect_hmdm_message (string, mandatory)", "Gửi tin nhắn cảnh báo tới thiết bị Android tương ứng dựa trên IP của nó."],
            ["connect_hmdm_push_send_group", "HMDM Send Message to Group", "connect_hmdm_group_name (string, mandatory), connect_hmdm_message (string, mandatory)", "Gửi tin nhắn đồng loạt tới tất cả các thiết bị thuộc một Nhóm nhất định trên HMDM."],
            ["connect_hmdm_change_group", "HMDM Change Group", "connect_hmdm_group_name (string, mandatory), connect_hmdm_group_action (string, optional - add/remove/replace)", "Thêm, xóa hoặc thay thế nhóm thiết bị trên HMDM."],
            ["connect_hmdm_change_config", "HMDM Change Configuration", "connect_hmdm_config_id (integer, mandatory)", "Thay đổi cấu hình/profile hoạt động của thiết bị dựa trên ID cấu hình trong HMDM."]
        ],
        [2.0, 1.6, 1.8, 2.1]
    )

    # Coding breakdown
    add_heading_2("4.4. Phân tích chi tiết mã nguồn và thuật toán xử lý")
    add_paragraph("Mỗi kịch bản Python trong ứng dụng được phát triển bằng ngôn ngữ Python 3, tuân thủ nghiêm ngặt chuẩn giao tiếp không dùng thư viện ngoài (sử dụng urllib.request để gọi API) nhằm đảm bảo hiệu năng và tính ổn định trên Forescout CounterACT Appliance.")

    # 4.4.1 Authorization
    add_heading_3("4.4.1. Kịch bản Xác thực: hmdm_authorization.py")
    add_paragraph("Kịch bản này chịu trách nhiệm gửi yêu cầu đăng nhập đến Headwind MDM để nhận mã JWT token. Token này sau đó được lưu trữ trong bộ nhớ tạm thời của Connect và tự động truyền vào các kịch bản khác thông qua tham số `connect_authorization_token`.")
    add_paragraph("Thuật toán mã hóa mật khẩu:", bold_prefix="Lưu ý đặc biệt: ")
    add_paragraph("HMDM yêu cầu mật khẩu gửi qua API phải được băm (hash) bằng MD5 và chuyển thành chữ in hoa (uppercase). Do đó, kịch bản thực hiện băm như sau:")
    add_code_block('md5_hash = hashlib.md5(password.encode("utf-8")).hexdigest()\nmd5_upper = md5_hash.upper()')
    
    add_paragraph("Endpoint API sử dụng:")
    add_bullet("Method: POST")
    add_bullet("URI: /rest/public/jwt/login")
    add_bullet("Request Headers: {'Content-Type': 'application/json; charset=utf-8'}")
    add_bullet("Request Body: { \"login\": \"<username>\", \"password\": \"<MD5_UPPERCASE_HASH>\" }")
    add_bullet("Response (Success 200): Trả về một đối tượng JSON chứa thuộc tính \"id_token\".")
    
    add_paragraph("Luồng xử lý chính của hàm:")
    add_numbered("1.", "Đọc thông tin cấu hình URL, Username, Password từ đối tượng toàn cục `params`.", "Đọc tham số:")
    add_numbered("2.", "Tính toán hash MD5 viết hoa của Password để bảo mật khi truyền trên mạng.", "Mã hóa:")
    add_numbered("3.", "Khởi tạo đối tượng `urllib.request.Request` gửi POST đến API Login của HMDM.", "Gọi API:")
    add_numbered("4.", "Đọc mã phản hồi HTTP. Nếu thành công (HTTP 200), phân tích JSON để trích xuất `id_token`.", "Nhận Token:")
    add_numbered("5.", "Ghi nhận token vào biến phản hồi: `response[\"token\"] = token` và đặt `response[\"succeeded\"] = True`.", "Trả kết quả:")
    
    # 4.4.2 Resolve
    add_heading_3("4.4.2. Kịch bản Phân giải Thuộc tính: hmdm_resolve.py")
    add_paragraph("Kịch bản này được kích hoạt khi Forescout phát hiện ra một thiết bị mạng có địa chỉ IP và cần phân giải các thuộc tính HMDM liên quan đến thiết bị đó. Kịch bản thực hiện một quy trình gồm 3 bước liên tuần tự:")
    
    add_paragraph("Bước 1: Tìm kiếm thiết bị để ánh xạ địa chỉ IP", bold_prefix="1. ")
    add_paragraph("Do Forescout chỉ biết địa chỉ IP của thiết bị trong mạng, kịch bản phải truy vấn danh sách thiết bị trên HMDM để tìm thiết bị có `publicIp` trùng khớp với IP của Forescout.")
    add_bullet("Endpoint: POST /rest/private/devices/search")
    add_bullet("Request Headers: {'Authorization': 'Bearer <token>', 'Content-Type': 'application/json'}")
    add_bullet("Request Body: { \"pageSize\": 1000, \"pageNum\": 1 }")
    add_bullet("Xử lý khớp dữ liệu: Kịch bản duyệt qua mảng các thiết bị trả về trong trường `data.devices.items` hoặc `data.items`, so khớp trường `publicIp` với IP hiện tại của host. Khi tìm thấy thiết bị khớp, kịch bản sẽ lấy ra hai thông tin then chốt: `number` (Device Number) và `configurationId`.")

    add_paragraph("Bước 2: Lấy thông tin chi tiết thiết bị bằng Device Number", bold_prefix="2. ")
    add_paragraph("Sau khi có Device Number từ Bước 1, kịch bản thực hiện gọi API plugin chi tiết của HMDM để lấy thông tin sâu về phần cứng và phần mềm.")
    add_bullet("Endpoint: GET /rest/plugins/deviceinfo/deviceinfo/private/{deviceNumber}")
    add_bullet("Dữ liệu thu thập: Model thiết bị (`model`), phiên bản hệ điều hành (`osVersion` hoặc `androidVersion`), thông tin phần cứng (`serial`, `cpu`), danh sách nhóm (`groups`), và danh sách các ứng dụng đã cài đặt (`applications` chứa tên các ứng dụng).")

    add_paragraph("Bước 3: Lấy tên Cấu hình (Configuration Name) bằng Configuration ID", bold_prefix="3. ")
    add_paragraph("HMDM chỉ lưu trữ cấu hình dưới dạng ID số (ví dụ: 12). Để hiển thị thân thiện trên Forescout Console, kịch bản thực hiện giải quyết tên cấu hình:")
    add_bullet("Endpoint chính: GET /rest/private/configurations/{configurationId}")
    add_bullet("Cơ chế dự phòng (Fallback): Nếu API chi tiết bị chặn do phân quyền, kịch bản sẽ gọi GET /rest/private/configurations/list để tải toàn bộ danh sách cấu hình của hệ thống, sau đó duyệt tìm bản ghi có `id == configurationId` để lấy thuộc tính `name`.")
    
    add_paragraph("Kết quả đầu ra của kịch bản:", bold_prefix="Kết quả: ")
    add_paragraph("Toàn bộ dữ liệu thu thập được gán vào dict `properties` và trả lại cho Forescout qua `response[\"properties\"]`.")

    # 4.4.3 Change Configuration
    add_heading_3("4.4.3. Kịch bản Thay đổi Cấu hình: hmdm_device_change_config.py")
    add_paragraph("Hành động này cho phép quản trị viên thay đổi tập chính sách (profile) đang áp đặt lên thiết bị Android từ xa thông qua Forescout.")
    add_paragraph("Luồng xử lý:")
    add_numbered("1.", "Tìm kiếm ID thiết bị trong HMDM: Sử dụng API `/rest/private/devices/search` và lọc theo địa chỉ IP của thiết bị đầu cuối tương tự như bước Resolve để lấy ID thiết bị (`id`) và cấu hình hiện tại (`configurationId`).", "Tìm ID:")
    add_numbered("2.", "Kiểm tra trùng lặp: Nếu cấu hình hiện tại trùng với ID cấu hình đích (`connect_hmdm_config_id`), kịch bản kết thúc sớm và báo thành công nhằm tiết kiệm băng thông.", "So sánh:")
    add_numbered("3.", "Cập nhật cấu hình: Nếu khác biệt, kịch bản gửi yêu cầu cập nhật hàng loạt (bulk update) thiết bị.", "Gửi yêu cầu:")
    add_bullet("Endpoint: PUT /rest/private/devices", level=1)
    add_bullet("Request Headers: Chứa JWT token xác thực.", level=1)
    add_bullet("Request Body: { \"ids\": [device_id], \"configurationId\": <target_config_id> }", level=1)
    add_bullet("Mô tả kỹ thuật: Định dạng cập nhật này sử dụng danh sách `ids` để gửi cập nhật cấu hình cho thiết bị cụ thể mà không làm ảnh hưởng hoặc ghi đè lên các thuộc tính bảo mật khác của thiết bị.", level=1)

    # 4.4.4 Change Group
    add_heading_3("4.4.4. Kịch bản Thay đổi Nhóm thiết bị: hmdm_device_change_group.py")
    add_paragraph("Kịch bản này hỗ trợ thay đổi phân loại nhóm của thiết bị di động trong HMDM. Đây là tính năng rất hữu ích để cách ly thiết bị khi phát hiện vi phạm.")
    add_paragraph("Các tham số đầu vào:")
    add_bullet("connect_hmdm_group_name: Tên nhóm đích (ví dụ: 'Quarantine', 'Sales').")
    add_bullet("connect_hmdm_group_action: Kiểu hành động thay đổi nhóm bao gồm:")
    add_bullet("'add': Thêm thiết bị vào nhóm mới (giữ nguyên các nhóm cũ của thiết bị).", level=1)
    add_bullet("'remove': Xóa thiết bị ra khỏi nhóm được chỉ định.", level=1)
    add_bullet("'replace' (Mặc định): Loại bỏ thiết bị khỏi tất cả các nhóm hiện tại của nó, chỉ gán duy nhất vào nhóm mới này.", level=1)
    
    add_paragraph("Luồng xử lý thuật toán phức tạp của Change Group:")
    add_numbered("1.", "Tìm thiết bị bằng IP thông qua POST `/rest/private/devices/search` để lấy ID thiết bị và danh sách nhóm hiện tại của thiết bị đó.", "Bước 1:")
    add_numbered("2.", "Truy vấn danh sách tất cả các nhóm trên HMDM bằng GET `/rest/private/groups/search` để đối chiếu tên nhóm nhập vào (`connect_hmdm_group_name`) và lấy ID của nhóm đích tương ứng.", "Bước 2:")
    add_numbered("3.", "Kiểm tra điều kiện: So khớp xem thiết bị đã nằm trong nhóm đích chưa để quyết định có cần gọi API hay không.", "Bước 3:")
    add_numbered("4.", "Thực hiện gọi API thay đổi nhóm hàng loạt (Group Bulk Update):", "Bước 4:")
    add_bullet("Endpoint: POST /rest/private/devices/groupBulk")
    add_bullet("Request Body: { \"ids\": [device_id], \"action\": \"set\" | \"remove\", \"groups\": [ { \"id\": <group_id>, \"name\": \"<group_name>\" } ] }")
    add_bullet("Lưu ý: Đối với hành động 'replace', kịch bản sẽ thực hiện hai bước API liên tiếp: Đầu tiên gửi yêu cầu xóa ('remove') toàn bộ các nhóm cũ của thiết bị, sau đó gửi yêu cầu thiết lập ('set') nhóm mới duy nhất.")

    # 4.4.5 Push messaging
    add_heading_3("4.4.5. Kịch bản Gửi tin nhắn cảnh báo: hmdm_push_send.py & hmdm_push_send_group.py")
    add_paragraph("Hai kịch bản này hỗ trợ gửi tin nhắn cảnh báo dạng popup đẩy trực tiếp lên màn hình thiết bị Android của người dùng cuối.")
    add_bullet("hmdm_push_send.py (Gửi tới thiết bị cá nhân): Khớp thiết bị bằng địa chỉ IP thông qua tìm kiếm, lấy ra `deviceNumber` và gọi API gửi tin nhắn cá nhân.", bold_prefix="Cá nhân: ")
    add_bullet("hmdm_push_send_group.py (Gửi tới toàn nhóm): Lấy thông tin tên nhóm, truy vấn danh sách nhóm để lấy `groupId` của nhóm đích, sau đó gửi tin nhắn tới toàn bộ thiết bị thuộc nhóm đó.", bold_prefix="Toàn nhóm: ")
    
    add_paragraph("Chi tiết API Messaging gửi tin nhắn:")
    add_bullet("Endpoint: POST /rest/plugins/messaging/private/send")
    add_bullet("Request Body (Gửi cá nhân):")
    add_code_block('{\n  "scope": "device",\n  "deviceNumber": "DEVICE_NUM_XYZ",\n  "groupId": 0,\n  "configurationId": 0,\n  "message": "Nội dung tin nhắn cảnh báo bảo mật"\n}')
    add_bullet("Request Body (Gửi nhóm):")
    add_code_block('{\n  "scope": "group",\n  "groupId": 105,   // ID của nhóm lấy từ API tìm kiếm nhóm\n  "message": "Tin nhắn gửi tới toàn bộ thiết bị trong nhóm"\n}')

    # Summary table of API endpoints
    add_heading_2("4.5. Bảng tổng hợp các API Endpoint của Headwind MDM sử dụng trong tích hợp")
    create_styled_table(
        ["Mục đích", "Phương thức HTTP", "URI Endpoint", "Loại xác thực"],
        [
            ["Đăng nhập & Lấy JWT Token", "POST", "/rest/public/jwt/login", "Không (Sử dụng Login/Password MD5)"],
            ["Tìm kiếm & So khớp thiết bị theo IP", "POST", "/rest/private/devices/search", "Bearer JWT Token"],
            ["Lấy thông tin chi tiết thiết bị", "GET", "/rest/plugins/deviceinfo/deviceinfo/private/{deviceNumber}", "Bearer JWT Token"],
            ["Lấy chi tiết một cấu hình", "GET", "/rest/private/configurations/{id}", "Bearer JWT Token"],
            ["Tải toàn bộ danh sách cấu hình", "GET", "/rest/private/configurations/list", "Bearer JWT Token"],
            ["Tìm kiếm & Lấy ID của nhóm thiết bị", "GET", "/rest/private/groups/search", "Bearer JWT Token"],
            ["Cập nhật cấu hình thiết bị", "PUT", "/rest/private/devices", "Bearer JWT Token"],
            ["Cập nhật nhóm thiết bị (Thêm/Xóa)", "POST", "/rest/private/devices/groupBulk", "Bearer JWT Token"],
            ["Gửi tin nhắn đẩy (Cá nhân/Nhóm)", "POST", "/rest/plugins/messaging/private/send", "Bearer JWT Token"]
        ],
        [2.5, 1.2, 2.5, 1.3]
    )

    # Chapter 5
    add_heading_1("Chương 5: Hướng dẫn đóng gói, cài đặt và vận hành chính sách")
    add_paragraph("Để đưa ứng dụng `hmdm_connect` vào hoạt động thực tế trên hệ thống Forescout CounterACT, quản trị viên cần thực hiện theo các bước hướng dẫn chi tiết dưới đây.")
    
    add_heading_2("5.1. Các bước đóng gói ứng dụng Connect App")
    add_paragraph("Ứng dụng eyeExtend Connect yêu cầu các tệp tin cấu hình và mã nguồn Python phải được nén ở cấp thư mục cao nhất của tệp tin ZIP (không nằm trong thư mục con).")
    add_numbered("1.", "Mở terminal trên Linux hoặc sử dụng công cụ nén trên Windows.", "Chuẩn bị:")
    add_numbered("2.", "Di chuyển vào bên trong thư mục chứa mã nguồn của `hmdm_connect` (chứa `property.conf`, `system.conf`, và các tệp `.py`).", "Định vị:")
    add_numbered("3.", "Thực hiện lệnh nén tất cả các tệp tin:", "Nén tệp:")
    add_code_block("zip -r hmdm_connect.zip property.conf system.conf *.py")
    add_numbered("4.", "Đảm bảo tệp tin đầu ra `hmdm_connect.zip` chứa trực tiếp các tệp tin cấu hình và kịch bản ở thư mục gốc của file nén.", "Kiểm tra:")

    add_heading_2("5.2. Nhập (Import) ứng dụng vào Forescout CounterACT")
    add_numbered("1.", "Đăng nhập vào phần mềm Forescout Console bằng tài khoản quản trị viên cấp cao.", "Bước 1:")
    add_numbered("2.", "Truy cập đường dẫn Options > eyeExtend > Connect.", "Bước 2:")
    add_numbered("3.", "Nhấp chuột chọn nút Import, sau đó tìm và chọn tệp tin `hmdm_connect.zip` vừa đóng gói.", "Bước 3:")
    add_numbered("4.", "Hệ thống sẽ đọc cấu hình từ file `system.conf` và hiển thị thông tin ứng dụng HMDM. Nhấp chọn Close để hoàn thành nhập.", "Bước 4:")
    add_numbered("5.", "Nhấp chọn Apply trên màn hình Options để lưu lại thiết lập của Connect Plugin. Hệ thống sẽ khởi động lại Connect Plugin trong giây lát.", "Bước 5:")

    add_heading_2("5.3. Cấu hình tham số kết nối đến máy chủ Headwind MDM")
    add_numbered("1.", "Tại màn hình cài đặt Option > Connect, bạn sẽ thấy ứng dụng HMDM xuất hiện trong danh sách.", "Bước 1:")
    add_numbered("2.", "Chọn HMDM và nhấp nút Add để thêm một kết nối server.", "Bước 2:")
    add_numbered("3.", "Trong cửa sổ cấu hình hiện ra, nhập các thông số kết nối:", "Bước 3:")
    add_bullet("Server URL: Nhập địa chỉ HMDM Server (ví dụ: http://10.120.170.213:8080).", level=1)
    add_bullet("Username: Tài khoản admin của HMDM.", level=1)
    add_bullet("Password: Mật khẩu admin của HMDM.", level=1)
    add_bullet("Authorization refresh interval: Nhập chu kỳ làm mới token (khuyến nghị giữ nguyên mặc định là 4 phút).", level=1)
    add_numbered("4.", "Nhấp vào nút Test để kiểm tra kết nối mạng và tính hợp lệ của tài khoản. Kịch bản `hmdm_test.py` sẽ được kích hoạt.", "Bước 4:")
    add_bullet("Nếu hiển thị 'Succeeded', kết nối thành công.", level=1)
    add_bullet("Nếu hiển thị 'Failed', kiểm tra lại địa chỉ URL của server, thông tin tài khoản và kết nối mạng giữa Appliance và Server.", level=1)
    add_numbered("5.", "Nhấp chọn OK, sau đó nhấp chọn Apply ở màn hình ngoài cùng để lưu lại cấu hình hoạt động.", "Bước 5:")

    add_heading_2("5.4. Xây dựng Chính sách (Policy) mẫu kiểm soát tuân thủ thiết bị Android")
    add_paragraph("Dưới đây là một kịch bản chính sách điển hình nhằm giám sát và thực thi an ninh tự động đối với thiết bị di động Android kết nối mạng nội bộ:")
    
    add_heading_3("Kịch bản chính sách: Phát hiện thiết bị Android chứa ứng dụng cấm và cách ly trên MDM")
    
    add_paragraph("Mục tiêu của chính sách: Phát hiện bất kỳ thiết bị Android nào được quản lý bởi HMDM có cài đặt ứng dụng độc hại hoặc không được phép (Ví dụ ứng dụng 'Telegram' hoặc ứng dụng hack game), thực hiện gửi tin nhắn cảnh báo tới người dùng và chuyển thiết bị đó sang nhóm 'Quarantine' để hạn chế quyền truy cập.")
    
    add_paragraph("Các bước thiết lập chính sách trên Forescout Console:")
    
    add_numbered("1.", "Tạo Policy mới: Vào thẻ Policies > chọn Add. Chọn Custom template để bắt đầu thiết lập chính sách từ đầu. Đặt tên chính sách là 'HMDM Android Compliance'.", "Bước 1:")
    add_numbered("2.", "Phạm vi chính sách (Scope): Chọn phân vùng mạng Wi-Fi hoặc mạng LAN nơi các thiết bị Android doanh nghiệp thường xuyên kết nối.", "Bước 2:")
    
    add_numbered("3.", "Thiết lập điều kiện lọc chính (Main Rule):", "Bước 3:")
    add_bullet("Điều kiện: Thiết bị được nhận diện là Android (OS bằng Android) VÀ thuộc tính `connect_hmdm_device_number` có giá trị (tức là thiết bị đã được đăng ký quản lý bởi HMDM).")
    
    add_numbered("4.", "Tạo Quy tắc phụ (Sub-rule 1): Thiết bị không tuân thủ chính sách phần mềm.", "Bước 4:")
    add_bullet("Điều kiện (Condition): Thuộc tính `connect_hmdm_apps` (Danh sách ứng dụng đã cài đặt trên HMDM) có chứa phần tử 'Telegram' (hoặc bất kỳ ứng dụng cấm nào theo chính sách doanh nghiệp).")
    add_bullet("Hành động thực thi (Actions) - Tự động kích hoạt khi thiết bị thỏa mãn điều kiện vi phạm:")
    add_bullet("Hành động 1: Chọn Action > Connect > HMDM Send Message. Nhập nội dung tin nhắn cảnh báo: \"Thiet bi cua ban vi pham chinh sach vi cai dat ung dung cam. Ban co 5 phut de go bo truoc khi thiet bi bi khoa.\"", level=1)
    add_bullet("Hành động 2: Chọn Action > Connect > HMDM Change Group. Nhập tham số tên nhóm là \"Quarantine\" và chọn kiểu hành động thay đổi nhóm là \"replace\". Hệ thống HMDM sẽ lập tức đưa thiết bị Android này ra khỏi nhóm làm việc cũ và đẩy vào nhóm cách ly.", level=1)
    add_bullet("Hành động 3 (Mạng): Thực hiện hạn chế truy cập mạng nội bộ bằng cách gán ACL hạn chế hoặc chuyển sang VLAN khách trên Switch/WLC thông qua Forescout Engine.", level=1)
    
    add_numbered("5.", "Tạo Quy tắc phụ (Sub-rule 2): Thiết bị tuân thủ tốt.", "Bước 5:")
    add_bullet("Điều kiện (Condition): Thiết bị KHÔNG cài đặt ứng dụng cấm.")
    add_bullet("Hành động thực thi (Actions): Đảm bảo thiết bị nằm trong nhóm làm việc bình thường (ví dụ: gán vào nhóm 'Sales' hoặc 'IT'), cho phép truy cập đầy đủ vào mạng doanh nghiệp.")
    
    add_numbered("6.", "Lưu và Kích hoạt Chính sách: Nhấp Finish, sau đó chọn Apply để lưu chính sách và bắt đầu quá trình giám sát tự động.", "Bước 6:")

    add_callout(
        "Giải pháp tích hợp này có thể hoạt động song song với các giải pháp bảo mật khác như Firewall hoặc AD. Khi Forescout thay đổi nhóm thiết bị trên HMDM, HMDM Launcher trên điện thoại Android sẽ lập tức nhận lệnh qua kênh WebSocket trong chưa đầy 3 giây, tự động khóa các ứng dụng nghiệp vụ nội bộ và ẩn các tài liệu mật, đảm bảo an toàn tuyệt đối cho dữ liệu doanh nghiệp.",
        "Ý NGHĨA AN NINH THỰC TẾ"
    )

    # Save document
    output_path = "/home/ru4f/Integration_HMDM_to_Forescout/Tailieu_Tichhop_Forescout_HeadwindMDM.docx"
    doc.save(output_path)
    print(f"Document successfully created at: {output_path}")

if __name__ == "__main__":
    create_document()
