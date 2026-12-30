"""Danh mục tài sản loạt "Phố Sáu Tư". Mỗi dòng: các trường ngăn bằng |. Trạng thái: co = Đã có, mot = Có một phần, lam = Cần làm, duyet = Chờ duyệt.

Đây là trạng thái lúc lập bảng 31/12/2026, giữ nguyên để lịch các đợt không xáo trộn. Trạng thái hiện tại, điểm và tệp mã nằm ở qa.csv."""
NV = """
Tũn|Tốt Trắng|Nhân vật chính|Lính quèn mặt vuông, sẹo má, mũ vành sắt có núm tròn cắm lông đỏ, áo chần giáp da, khiên gỗ bọc sắt|Thật thà, chậm, chỉ biết tiến|Từng ô một thôi.|Bước một ô là phải nhảy lấy đà|co|Vừa|
Móp|Tốt Đen|Bạn thân của Tũn|Lính gầy, ria mỏng, râu dê, mũ vành móp một góc, giáp tím than, khiên mẻ|Lanh chanh, đoán bừa mà hay trúng|Tớ biết rồi! À không.|Luôn đứng chặn ngay trước mặt Tũn|co|Vừa|
Bà Hậu Sấm|Hậu Trắng|Chính|Nữ tướng tóc bện, mày sắc, giáp ngực vàng cổ, váy chiến xẻ, áo choàng đỏ sẫm|Nhiệt tình quá đà, việc gì cũng ôm|Để bà! Đi luôn!|Phi một phát hết phố, phanh không kịp|co|Vừa|
Vua Khệ|Vua Trắng|Chính|Bụng phệ, râu muối tiêu, áo gấm ngà nẹp đỏ, cổ lông thú, vương miện chữ thập, kiếm gỗ|Hay lo, nhát, tốt bụng|Có ai chiếu tôi không đấy?|Đi đâu cũng mỗi lần một ô|co|Vừa|
Xe Lù|Xe Trắng|Chính|Hộ pháp to như tháp, giáp thép, vạt gạch, mũ răng thành mọc cỏ và một bông hoa|Hiền, cứng nhắc, mê làm vườn|Thẳng là thẳng.|Không biết rẽ, đi là thủng tường|co|Vừa|
Cụ Chéo|Tượng Trắng|Chính|Cụ già râu dài, kính, mũ nhọn xẻ rãnh, áo thụng ô trám, gậy có đèn|Thủ thư, nói vòng vo|Đi chéo cho nhanh, con ạ.|Cả đời chưa đặt chân lên ô tối|co|Vừa|
Mã Bạc|Mã Trắng|Chính|Kỵ sĩ đưa thư, ria vểnh, kính, mũ sắt đầu ngựa có bờm, túi thư|Đưa thư, hay nhầm, sợ làm phiền|Thư đến! Chắc là đúng.|Giao thư theo chữ L nên luôn đi quá nhà|co|Vừa|
Vua Ủ|Vua Đen|Chính|Áo tím, ria rủ, bọng mắt, mắt lúc nào cũng díp, tay cầm chén trà|Chậm, mê trà, ngủ đâu cũng được|Uống chén trà đã.|Ngủ đứng mà vẫn đúng ô|co|Vừa|
Cô Hậu Tím|Hậu Đen|Chính|Búi tóc, kính, cổ áo cao, giáp tím, thước dài|Giám thị nghiêm mà mềm, ghét lệch ô|Đúng luật thì cô cho qua.|Dừng lúc nào cũng đúng vạch|co|Vừa|
Tượng Lép|Tượng Đen|Chính|Gầy, má hóp, ria mỏng, mũ nhọn tím, áo thụng than|Tự ái, ghét bị gọi là Voi|Tượng! Không phải Voi!|Ai gọi Voi là rống lên|co|Vừa|
Mã Lò Xo|Mã Đen|Chính|Ria dày, mũ sắt đầu ngựa đen, giày gắn lò xo|Khoe khoang, tốt bụng|Chữ L, hiểu chưa?|Nhảy qua đầu mọi người, hay đáp nhầm|co|Vừa|
Dì Gạch|Xe Đen|Chính|Chủ lò bánh vai rộng, khăn trùm có vành gạch răng thành, tạp dề vá|Chủ lò bánh, nóng tính, thương người|Bánh nóng, tránh đường!|Đẩy xe bánh thẳng băng, ai cũng phải né|mot|Vừa|
Tích Tắc|Đồng hồ cờ|Người kể chuyện|Trọng tài mặc nguyên cái đồng hồ cờ hai mặt, mũ quả dưa có nút bấm, kính một mắt, ria như hai kim|Đứng ngoài hai phe, hay tự dính luật|Tôi chỉ đếm thôi nhé.|Kể vội là kim nhảy hai nấc|co|Vừa|
Bác Nắp|Nắp hộp cờ|Phụ thường gặp|Chủ quán hói, ria vểnh, tạp dề xanh, đeo nắp hộp cờ sau lưng, khăn vắt vai|Chủ Quán Trà Hộp, điềm đạm, tiếc của|Vào đây ngồi, ván sau lại ra.|Gập người lại là đóng quán|lam|Vừa|
Bầy Tốt Trắng|Tốt Trắng|Quần chúng|Bảy lính mũ sắt nẹp đỏ, mỗi người một mặt, một kiểu râu|Nói đồng thanh, lệch một nhịp|Dạ có!|Xếp hàng kín cả phố|co|Dễ|
Bầy Tốt Đen|Tốt Đen|Quần chúng|Bảy lính giáp tím than, mỗi người một mặt|Hay chỉ tay cùng lúc|Bắt!|Quay đầu răm rắp|co|Dễ|
Bé Tốt Lạc|Tốt Trắng|Phụ thường gặp|Lính mới nhỏ con, mũ rộng quá đầu, mặt ngơ ngác|Đi lạc giỏi nhất phố|Hàng tôi đâu rồi?|Bước nửa ô một lần|lam|Dễ|
Anh Họ Tũn|Tốt Trắng|Khách một tập|Cao hơn Tũn nửa cái đầu, gầy, mặt nhăn, toát mồ hôi|Lúc nào cũng vội|Nhanh lên em ơi!|Nhấp nhổm một chỗ|lam|Dễ|
Chuột Thóc|Con vật|Khách một tập|Chuột xám ôm hạt thóc|Ăn không biết no|Chít.|To dần theo từng ô|lam|Vừa|SV002
Vịt Cao Su|Đồ vật|Khách hai tập|Vịt vàng bóng, mắt tỉnh bơ|Không nói, chỉ kêu|Quéc.|Đặt đâu tắc đó|lam|Dễ|DC516
Robot Chấm|Máy|Khách một tập|Hộp bo góc, mặt màn hình, một bánh xe|Chấm điểm mọi thứ, tò mò|Trừ hai.|Con số nhảy trước khi nói|lam|Vừa|
Khách Dẹt|Quân cờ đam|Khách một tập|Tròn dẹt, hai râu ăng ten bằng giấy bạc|Kiêu kỳ, thật ra nhớ nhà|Luật bên tôi khác.|Nhảy qua đầu người ta để chào|lam|Dễ|
Ô e5 biết nói|Ô cờ|Khách một tập|Tấm ô vuông có mắt, đội mũ tắm|Mệt vì bị giẫm suốt|Cho em tắm cái đã.|Trượt đi bằng bọt xà phòng|lam|Dễ|
Hậu Dự Phòng|Hậu Trắng|Khách một tập|Như Bà Hậu nhưng giáp xỉn, phủ bụi và mạng nhện|Ngại, chờ bốn mươi năm|Có ai gọi tôi không?|Bước ra là rơi bụi|lam|Dễ|
Dân làng cổ|Quân cờ cổ|Khách một tập|Nông dân áo nâu, nón lá, mỗi người một mặt|Hễ thấy lạ là lạy|Thần linh!|Bước một ô là tự vỗ tay|lam|Vừa|
Đàn voi cổ|Con vật|Khách một tập|Bốn voi gỗ có bành|Hiền, hay hoảng|(rống)|Chạy chéo thành hàng|lam|Khó|
Nữ hoàng 1770|Người gỗ|Khách một tập|Váy phồng xanh, tóc trắng cao ngất, nốt ruồi, quạt tay|Thích thắng|Đi tiếp đi, máy.|Nghiêng đầu là tóc quệt nến|lam|Khó|
Người trốn trong máy|Người gỗ|Khách một tập|Người hói gập mình trong tủ máy, nghiến răng, cây nến nhỏ|Cáu vì mất chỗ|Chỗ này có người rồi!|Chỉ thấy đôi mắt trong tối|lam|Dễ|
Xe Cổ Cắn Khiên|Quân cờ cổ|Khách một tập|Lính ngà cổ, mắt lo âu, cắn mép khiên|Lo âu|(rộp rộp)|Càng lo càng cắn nhanh|lam|Vừa|
Vua Cổ|Quân cờ cổ|Khách một tập|Vua ngà ngồi ngai, râu xoắn, kiếm ngang đùi|Không chịu đứng dậy|Hừm.|Đi đâu cũng mang theo ghế|lam|Vừa|
Hậu Cổ|Quân cờ cổ|Khách một tập|Hậu ngà trùm khăn, tay chống má|Chán đời|Lại nữa à.|Thở dài là khói bay|lam|Vừa|
"""
BC = """
Phố chính|Ngoài trời|Đường ô vuông, hai dãy nhà hai phe, cây, sạp, cổng chào|co|Vừa|
Phố đêm hội|Ngoài trời|Phố tím đêm, dây đèn màu, trăng, băng rôn luật|co|Vừa|
Toàn cảnh phố|Ngoài trời|Bàn cờ bay trên mây, đủ 32 nhà, nhìn từ trên cao|co|Khó|
Quảng trường đồng hồ|Ngoài trời|Bệ tròn, cột đồng hồ Tích Tắc, bốn lối ra|co|Vừa|
Chợ Ô Sáng|Ngoài trời|Năm sạp mái vải màu, thùng hàng, lối đi hẹp|co|Vừa|BC031
Hồ công viên|Ngoài trời|Hồ tròn viền đá, vịt, cây; cần thêm bờ hồ cận cảnh|mot|Dễ|BBC-031
Mép bàn trên mây|Ngoài trời|Viền gỗ khắc a tới h, bên dưới là biển mây|mot|Vừa|BC057
Ngã tư đèn|Ngoài trời|Bốn đường ô vuông, đèn giao thông có mũi tên chéo|lam|Vừa|BC048
Vườn Xe Lù|Ngoài trời|Góc a1, hàng chậu hoa thẳng băng, ghế gỗ|lam|Vừa|BC065
Phố sương mù|Ngoài trời|Phố chính phủ sương, chỉ hiện ô đi được|lam|Khó|BC167
Đường chạy tám làn|Lễ hội, thể thao|Tám cột bàn cờ thành tám làn chạy, khán đài hai bên|lam|Vừa|BC046
Sân khấu lễ hội|Lễ hội, thể thao|Bục gỗ, phông vải, hàng ghế, đèn rọi|lam|Vừa|BC067
Bếp lễ hội|Lễ hội, thể thao|Bếp dài, nồi lớn, cửa nặng, ống khói|lam|Vừa|BC037
Bục Phong Cấp hàng 8|Đặc biệt|Bục tròn ở hàng tám, vòng sáng, bốn cửa chọn quân|mot|Khó|
Cổng dịch chuyển|Đặc biệt|Hai vòng xoáy xanh và hồng đặt trên phố|co|Vừa|
Quán Trà Hộp|Trong nhà|Hộp cờ mở nắp, bàn gỗ, ấm trà, khăn xanh|co|Vừa|
Đáy hộp cờ tối|Trong nhà|Góc tối dưới lớp vải, bụi bay, một khe sáng|lam|Dễ|
Lâu đài Trắng|Trong nhà|Nhà Vua Trắng đã có mặt ngoài; cần đại sảnh và ngai|mot|Vừa|
Lâu đài Đen|Trong nhà|Nhà Vua Đen đã có mặt ngoài; cần phòng trà|mot|Vừa|
Phòng ngủ Vua|Trong nhà|Giường cao, rèm, cửa sổ nhìn chéo ra phố|lam|Vừa|BC335
Nhà Tũn|Trong nhà|Nhà Tốt đã có mặt ngoài; cần bếp nhỏ và giường tầng|mot|Vừa|
Tháp Xe bên trong|Trong nhà|Cầu thang cắt lớp tám tầng, mỗi tầng một cửa|lam|Khó|
Thư viện Đường Chéo|Trong nhà|Giá sách xếp chéo, đèn chéo, bàn nửa sáng nửa tối|lam|Vừa|BC076
Lớp học|Trường học|Lớp buổi tối cho người đi làm: bàn ghế xếp ô vuông, bảng xanh, cửa kính|lam|Vừa|BC015
Sân trường|Trường học|Sân ô vuông, cột cờ, trống, cổng; tòa trường đã có|mot|Vừa|BC034
Bưu điện|Công sở|Quầy gỗ, tường 64 ngăn thư theo tọa độ|lam|Vừa|BC207
Phòng xử kiện|Công sở|Bục cao, bàn hai bên trắng đen, tượng cân|lam|Vừa|BC248
Xưởng máy|Công sở|Bánh răng, ống khói, băng chuyền, bảng nút|lam|Vừa|
Ga tàu chéo|Công sở|Tàu và ray chéo đã có; cần sân ga và bảng giờ|mot|Vừa|BBC-090
Phố thời cổ|Thời gian, vũ trụ|Làng gỗ, cát vàng, cọc và bàn cờ chưa tô màu|lam|Khó|
Cung điện 1770|Thời gian, vũ trụ|Sảnh nến, gương, thảm đỏ, bàn đặt máy đánh cờ|lam|Khó|
Trạm vũ trụ|Thời gian, vũ trụ|Khoang tròn, tường có rãnh cài quân, cửa sổ thấy Trái Đất|lam|Khó|BBC-270
"""
TP = """
Tũn hóa Mã|Tũn|Mũ sắt đầu ngựa, đuôi, ủng móng guốc|Khó
Móp hóa Hậu|Móp|Mặt Móp ria mép trong bộ giáp váy của Hậu, vương miện xiên|Vừa
Xe Lù lộn ngược|Xe Lù|Trồng cây chuối, cỏ trên mũ chúc xuống|Dễ
Bà Hậu thời cổ|Bà Hậu Sấm|Áo vải thô, vương miện gỗ bé xíu|Vừa
Tượng Lép hóa voi|Tượng Lép|Voi xám đội mũ tượng, vòi mềm|Khó
Tũn khổng lồ|Tũn|Phóng to bằng nhà, mũ chạm mây|Dễ
Tũn tí hon|Tũn|Bằng hạt thóc|Dễ
Tũn màu Đen|Tũn|Đổi bảng màu sang phe Đen|Dễ
Móp màu Trắng|Móp|Đổi bảng màu sang phe Trắng|Dễ
Bảy bản sao Tũn|Tũn|Bảy Tũn, mỗi bản lệch một chi tiết|Dễ
Vua Khệ giả Tũn|Vua Khệ|Vua đội mũ vành sắt, ôm khiên gỗ|Vừa
Tũn áo thần|Tũn|Áo choàng vàng, vòng hoa, hào quang|Vừa
Xe Lù có bánh xe|Xe Lù|Bốn bánh gỗ, càng xe|Vừa
Móp đội khăn máy|Móp|Khăn xếp, áo choàng của cỗ máy|Vừa
Tích Tắc sơ sinh|Tích Tắc|Đồng hồ nứt dán băng cá nhân, mũ ngủ|Vừa
Hai Vua già đi|Vua Khệ, Vua Ủ|Râu dài, lưng còng, kính|Vừa
Vua Khệ áo tím|Vua Khệ|Mặc áo của Vua Ủ|Dễ
Vua Ủ áo đỏ|Vua Ủ|Mặc áo của Vua Khệ|Dễ
Quân cờ mặc đồ phi hành|Cả đội|Mũ kính, bình khí, bảng tên|Vừa
Tám bà Hậu áo khác màu|Bà Hậu Sấm|Tám màu áo, tám kiểu lườm|Vừa
Móp hóa ấm trà|Móp|Ấm tím có mắt, mày và ria của Móp|Vừa
Tốt hóa quạt|Bầy Tốt Đen|Mặt lính kẹt giữa lồng quạt|Vừa
Tốt hóa xương rồng|Bầy Tốt Đen|Xương rồng trong chậu, ria mép, mặt cáu|Dễ
Vua Khệ tóc mới|Vua Khệ|Đầu cạo một nửa, vương miện tụt|Dễ
Tích Tắc nửa đen nửa trắng|Tích Tắc|Mặt sơn chia đôi, còn ướt|Dễ
Vua Ủ mộng du|Vua Ủ|Mũ ngủ, tay giơ trước mặt|Dễ
Học sinh mọc râu|Bầy Tốt Trắng|Ba lính ngồi thi tới lúc râu dài tới bụng|Dễ
Tũn hóa Xe|Tũn|Tháp nhỏ trên đầu Tũn|Vừa
Vua Khệ mặc quần đùi|Vua Khệ|Cởi trần, bụng phệ, quần đùi chấm bi|Dễ
Mặt đỏ bừng vì cay|Bà Hậu Sấm, Vua Ủ|Mặt đỏ, khói hai bên tai|Dễ
Quân cờ bịt khăn|Cả phố|Ba mẫu khăn: đen, đỏ, hoa|Dễ
Bóng ma Tốt|Tũn|Tốt trong suốt viền sáng|Dễ
Tũn mộng du|Tũn|Mũ ngủ, mắt nhắm, bước hai ô|Dễ
Bà Hậu nhiều tay|Bà Hậu Sấm|Sáu tay ôm sáu việc|Vừa
Vua Khệ siêu nhân|Vua Khệ|Áo choàng, tay xắn, ngực ưỡn|Vừa
Bà Hậu ướt sũng|Bà Hậu Sấm|Tóc xẹp, nước nhỏ giọt|Dễ
"""
DC = {
'Biển, bảng, chữ': 'Biển CẤM VỤT HAI Ô;Biển CẤM ĐỨNG YÊN;Biển TRẮNG ĐI TRƯỚC;Biển NHÀ VỆ SINH;Biển đổi kiểu đi;Biển chào năm mới;Biển số nhà lật;Bảng chữ a tới h;Bảng số 1 tới 8;Bảng luật chữ nhỏ;Bảng luật mới;Bảng xử thua;Bảng điểm nổi;Bảng điểm đeo ngực;Bảng đặt lịch;Bảng đề bài;Bảng tỉ số;Bảng đếm;Bộ đếm lặp x3;Bộ đếm bước;Dấu chấm than nổi;Dấu chấm hỏi nổi;Dấu thăng khổng lồ;Màn hình quảng cáo;Đinh ghim lớn;Bia đá khắc luật',
'Đồ ăn, đồ uống': 'Xô trà;Chén trà;Ấm trà;Gói trà;Viên trà lơ lửng;Bánh mì;Giỏ bánh mì;Bánh sinh nhật;Bánh cưới;Bánh hội;Đĩa Tốt độc;Nồi canh;Bát canh;Nồi lẩu;Nồi cơm sôi;Bát phở;Bát bún;Bát cháo;Mâm cơm;Gói xôi;Mớ rau;Mớ hành;Cọng rau;Hạt thóc;Bao thóc;Bao gạo;Lọ thuốc ho;Khiên bánh quy',
'Nội thất, đồ nhà': 'Gương đứng;Gương lớn giữa phố;Gương tay;Ghế đá;Ghế tiệc;Ghế dời;Ghế gỗ quán;Ghế nghỉ;Bàn trà nửa sáng nửa tối;Khăn trải bàn;Tủ quần áo;Thùng gỗ;Bồn tắm;Bàn chải;Khăn tắm;Chăn bông;Chăn bọc đồ;Bông gòn;Rèm cửa;Dây phơi;Quần áo phơi;Quạt trần;Quạt nan;Lò nướng;Lò bánh;Chổi;Muôi gỗ;Đèn dầu;Nến cung điện;Đồng hồ cát lớn;Hai đồng hồ hỏng;Thùng rác;Xe nôi;Chậu hoa;Bình tưới;Bó hoa vườn;Hộp thư;Tiệm sành sứ;Hộp vương miện rỗng;Hộp quà nơ đỏ',
'Xe cộ, máy móc': 'Xe buýt phố;Trạm chờ xe buýt;Xe kem;Xe cứu hộ;Xe cứu hỏa;Vòi cứu hỏa;Vô lăng;Đèn giao thông phố;Máy bay giao hàng;Hộp hàng;Đĩa bay;Máy nhân bản;Máy phong cấp;Cần gạt máy;Bốn nút bấm;Nút HÒA;Nút bấm giờ;Máy chụp ảnh;Điện thoại phố;Điện thoại ống loa;Bộ đàm;Loa giấy;Micro tường thuật;Quạt công nghiệp;Còi báo cháy;Đồng hồ khí;Bánh răng xáo nhà;Tay quay khổng lồ;Đường ray lệch;Cối xay đu quay',
'Lễ hội, thể thao': 'Đèn lồng khổng lồ;Pháo giấy cỡ lớn;Cúp;Huy chương;Súng hiệu;Rào chắn;Vạch đích;Xà nhảy;Dây kéo co;Vạch giữa sân;Quả bóng;Cờ cổ vũ;Còi trọng tài;Khăn bịt mắt;Hai mươi bàn cờ nhỏ;Thực đơn hội;Quầy bán lại;Núi đồ thất lạc;Số thứ tự;Cổng hội biết nói',
'Trường học, giấy tờ': 'Bàn ghế lớp;Bài kiểm tra;Bút đỏ;Bút chì;Phấn vẽ;Vở ô bàn cờ;Thước cô Hậu;Thước dây;Cột cờ;Cổng trường khóa;Giấy mời phụ huynh;Đơn xin nghỉ;Phiếu phạt tốc độ;Hóa đơn;Danh sách điểm danh;Sơ đồ chỗ ngồi;Bản đồ ngõ trốn;Bản đồ ghép;Bản đồ 64 nhà;Tờ luật cũ;Túi thư;Phong bì có tem;Thư mời;Thiệp mời đôi;Báo dán cửa;Sách dày;Búa xử kiện;Dải băng hiện trường',
'Đồ mặc, đồ cầm tay': 'Khiên Tũn;Khiên gỗ cổ;Vương miện;Váy Hậu may sẵn;Bốn chiếc mũ quân;Áo choàng đổi màu;Áo choàng siêu nhân;Áo mưa;Mũ ngủ;Mũ có đồng hồ;Mũ bảo vệ;Mũ phi hành;Mặt nạ trộm;Kính râm;Kính lúp;Đèn pin;Đèn gậy cầu;Ngọn giáo dài;Dép đi băng;Đôi giày thẳng;Đôi giày chéo;Lò xo gắn đế;Ô che mưa;Ô hỏng;Giỏ đi chợ;Chìa khóa;Băng cá nhân;Băng dính miệng;La bàn;Dù nhảy',
'Đồ nghề, vật liệu': 'Cáng khiêng;Xô nước;Xô sơn;Chổi sơn;Thang gấp;Hộp đồ nghề;Kéo cắt tóc;Cuộn dây;Dây buộc giường;Lò xo bẫy;Hàng rào gỗ;Chướng ngại chất đống;Cầu dây;Ngói vỡ;Cửa kính vỡ;Tường vỡ hình Xe',
'Cửa, cổng, công trình': 'Bục Phong Cấp;Cổng thời gian;Cổng dịch chuyển đôi;Cửa sau quán;Cửa bị kẹt;Cửa bếp nặng;Cửa thành nặng;Hai cánh cửa f và g;Cửa nhà có số chẵn;Ổ khóa tầng;Cầu thang;Bậc thềm;Dốc phố;Đồi giữa phố;Lỗ vuông;Kho thóc;Tượng đài;Rãnh cài quân;Nắp hộp cờ khổng lồ;Hộp cờ đam;Nĩa khổng lồ',
'Đồ thời cổ': 'Kiệu rước;Chiến xa cổ;Bó cỏ;Tủ máy đánh cờ;Cần tay gỗ',
'Con vật, thứ nhỏ': 'Con vẹt;Con dê;Chim sẻ;Tổ chim;Cọng rơm;Mạng nhện;Bảy vịt con;Vòi voi phun nước',
}
DC_CO = {'Biển CẤM VỤT HAI Ô':'canh.js (hoi)','Đèn lồng khổng lồ':'canh.js (denLong)','Giỏ đi chợ':'nv.js (gio)','Túi thư':'nv.js (ma, tui)','Đèn gậy cầu':'nv.js (gayDen)','Chén trà':'nv.js (chenTra)','Ấm trà':'canh.js, dien.js','Khiên Tũn':'nv.js (khien)','Thước cô Hậu':'nv.js (thuoc)','Máy bay giao hàng':'canh.js (pho)','Hộp hàng':'canh.js (pho)','Cổng dịch chuyển đôi':'canh.js (cong)'}
DC_MOT = {'Vương miện':'đang gắn liền đầu Vua, Hậu; cần tách rời','Cổng thời gian':'đổi màu và viền từ cổng dịch chuyển','Bảng chữ a tới h':'chữ khắc trên viền bàn đã có','Bảng số 1 tới 8':'số khắc trên viền bàn đã có'}
KHO = set('Bảy vịt con;Máy nhân bản;Máy phong cấp;Cối xay đu quay;Xe cứu hỏa;Tủ máy đánh cờ;Chiến xa cổ;Tường vỡ hình Xe;Vòi voi phun nước;Cầu dây;Dây kéo co;Bánh răng xáo nhà'.split(';'))
VUA = set('Xe buýt phố;Xe kem;Xe cứu hộ;Đĩa bay;Máy bay giao hàng;Bục Phong Cấp;Kiệu rước;Tay quay khổng lồ;Đường ray lệch;Lò bánh;Quạt công nghiệp;Tiệm sành sứ;Cổng hội biết nói;Cổng trường khóa;Hai mươi bàn cờ nhỏ;Núi đồ thất lạc;Con vẹt;Con dê;Chim sẻ;Bánh cưới;Bánh sinh nhật;Cửa kính vỡ;Ngói vỡ;Hàng rào gỗ;Kho thóc;Tượng đài;Đồng hồ cát lớn;Hai đồng hồ hỏng;Nồi lẩu;Váy Hậu may sẵn;Cổng thời gian;Mũ phi hành;Dù nhảy;Quần áo phơi;Rèm cửa;Đồi giữa phố;Lỗ vuông;Cầu thang;Máy chụp ảnh;Trạm chờ xe buýt;Gương lớn giữa phố'.split(';'))
HU = {
'Ánh sáng, vệt sáng': 'Ô sáng vàng;Ô đỏ nhấp nháy;Ô khống chế sáng;Dấu tay phát sáng;Dấu X đỏ quanh ô;Tia chiếu chéo;Tia nhìn đỏ;Hai tia nối;Lưới chéo sáng;Vạch thẳng sáng;Vạch chéo sáng;Tam giác sáng dưới chân;Đường nối sáng;Ô sáng theo tiếng gậy;Từ khóa sáng lên;Hào quang;Đèn rọi;Đèn báo động đỏ;Thông báo đỏ;Ánh đèn ấm;Tắt đèn hàng loạt;Ô vuông vẽ phấn;Hình vuông lồng nhau;Đường đi vẽ nét đứt;Vệt chữ L trên sàn;Vệt chữ L trên trời',
'Trời, thời tiết': 'Mưa;Mây đen kéo;Sương mù;Ánh trăng;Bình minh tràn phố;Ánh hoàng hôn;Mặt trời chạy vụt;Mặt trời giật lùi;Trái Đất ngoài cửa sổ;Bụi bay trong sáng;Luồng gió',
'Khói, bụi, lửa, nước': 'Bụi tung;Bụi hắt hơi;Bột tung;Khói khét;Khói nến;Khói biến hình;Tan thành khói;Lửa hoạt hình;Tia lửa ghép;Chập điện;Hơi nóng rung;Nước phun;Vệt nước;Mồ hôi văng;Bong bóng khí;Pháo giấy;Nổ pháo giấy',
'Chuyển động, máy quay': 'Vệt vút tốc độ;Tua nhanh;Tua ngược;Bay vòng cung;Bật nảy;Quay tít;Đồ bay vòng;Rơi từ trên trời;Nhảy qua đầu;Mũ rơi chậm;Mũ bay;Chóng mặt;Rung mình;Cận mắt;Mắt liếc dây chuyền;Hàng người né;Xoay cạch từng nấc;Dây rối điều khiển;Màn hình tối;Hình đối xứng gương;Không trọng lực',
'Biến hình': 'Lốc sáng biến hình;Phóng to từng nấc;Bóng đổ khổng lồ;Đổi màu loang;Mặt đổi màu;Mất màu;Màu loang theo ô;Nhân bản nhấp nháy;Tan thành ánh sáng;Bóng mờ trong suốt;Râu mọc dài;Rêu mọc;Tay nhân lên;Xẹp như bóng;Keo dính chân',
'Biến dạng phố, đồ vật': 'Nhà trượt đổi chỗ;Phố xoay;Mép phố gợn sóng;Mặt gương gợn sóng;Xoáy thời gian;Xoáy cổng;Ô băng trượt;Lỗ đen vuông;Tường vỡ;Kính vỡ;Mái thủng;Cầu rung;Cổng rung;Hộp lắc;Ngõ hẹp ép lại;Tầng nhà cắt lớp;Nĩa cắm rung;Tia sáng đĩa bay',
'Chữ, số, ký hiệu': 'Đếm số nảy;Số giờ trên đầu;Số điểm bay lên;Bộ đếm trên đầu;Dấu bật trên đầu;Chữ lặp nảy ba lần;Tọa độ nổi trên ô;Bảng tường thuật;Bảng điểm lật;Lịch bay từng tờ;Vòng ngắm;Tầm ngắm;Mũi tên thoát;Mũi tên giục;Sóng âm hai phía;Vòng tròn âm thanh;Sóng đỏ phản đòn;Bong bóng ngủ Zzz;Trái tim bay;Cờ trắng bật lên',
}
HU_CO = {'Vệt vút tốc độ':'dien.js (cảnh 3)','Ô sáng vàng':'dien.js (oSang)','Bụi tung':'dien.js (bui)','Mồ hôi văng':'nv.js (giot)','Ánh đèn ấm':'canh.js (hoi)','Bật nảy':'dien.js (nay, coc)','Bay vòng cung':'dien.js (coc)'}
HU_MOT = {'Ánh trăng':'cảnh đêm hội đã có trăng, cần bản không đèn','Vệt chữ L trên trời':'chuỗi chấm vòng cung của Mã đã có trong toàn cảnh','Xoáy cổng':'vòng cổng đã có, cần cho xoáy','Bong bóng ngủ Zzz':'mắt nhắm đã có, thiếu chữ Z'}
HU_KHO = set('Sương mù;Không trọng lực;Nhà trượt đổi chỗ;Phố xoay;Mất màu;Màu loang theo ô;Mặt gương gợn sóng;Mép phố gợn sóng;Tường vỡ;Kính vỡ;Tầng nhà cắt lớp;Lốc sáng biến hình;Nước phun;Lửa hoạt hình;Rơi từ trên trời;Xoáy thời gian;Bình minh tràn phố'.split(';'))
AT = {
'Va chạm, rơi, vỡ': 'Phịch;Hự nặng;Bộp trúng đầu;Đụng cốp;Cộc đầu;Tường đổ;Rào đổ;Xoong nồi đổ;Đổ vỡ loảng xoảng;Sành vỡ;Ngói vỡ;Cạch rơi;Dính bẹp;Ôm bẹp;Nĩa cắm phập;Cắn rộp;Lộp bộp chốt;Đất rung',
'Bay, vút, trượt': 'Vút;Bay vèo;Né vèo;Rơi vù;Trượt két;Phanh rít;Hụt chân á;Cánh quạt vù;Lườm xoẹt;Gió thổi mũ;Gió thổi rơm;Gió hú nhẹ;Quạt gầm',
'Máy, chuông, còi': 'Còi bắt quả tang;Còi cứu hỏa;Còi trọng tài;Còi trận đấu;Còi báo động;Còi tàu;Còi xe dồn;Súng hiệu;Chuông cưới;Chuông hẹn giờ;Chuông chợ đóng;Điện thoại reo;Thông báo dồn;Bíp;Bíp cảnh báo;Ting hòa;Ting nhận lệnh;Ting dấu tốt;Tè dấu dở;Đếm ting ting;Bộ đếm tích;Tích tắc dồn;Đếm ngược;Máy tính tít;Máy in người;Máy chập;Robot nói;Bộ đàm rè;Bánh răng quay;Tua băng;Đĩa bay ù ù;Cổng hút;Bật ra pốp;Xoáy thời gian;Gương ngân;Cối xay kẽo kẹt',
'Cửa, gỗ, đồ vật': 'Cửa sập;Cửa két;Cửa mở két;Cửa thành nghiến;Cổng két;Mở cửa hàng;Khóa cạch;Gõ cửa cộc;Gậy gõ;Búa gõ;Gỗ nghiến;Ghế kéo;Kẹt cọt kẹt;Dây kéo;Cạch xoay;Cạch cạch đi quân;Cạch chiếu hết;Hộp lắc lộc cộc;Bước chân đế gỗ;Bước chân lạ;Bật lò xo;Lò xo boing;Tắt đèn phụp;Quét sơn;Phong bì sột soạt;Bút sột soạt;Phấn viết;Lật sách',
'Nước, lửa, hơi, biến hình': 'Rót trà;Ấm reo;Tõm nước;Tõm nồi lẩu;Nước phun;Nước nhỏ giọt;Mưa rơi;Sấm xa;Lửa tí tách;Thổi nến;Xì khí;Xì hơi;Phồng to;Bùm khói;Bùm pháo giấy;Biến hình',
'Con vật, đêm': 'Voi rống;Ngựa hí;Vẹt nhại;Vịt kêu quéc;Chim chíp;Gà gáy;Dế đêm;Cú đêm',
'Miệng, đám đông': 'Gọi Ê vang;Gọi dồn;Ngáp dây chuyền;Ngáy;Hắt xì;Ho khụ;Ho giả;Hít hà cay;Răng đánh cầm cập;Giật mình á;Thở phào;Huýt sáo đi dạo;Chạy lạch bạch;Nhấp nhổm;Chen lấn;Hàng người càu nhàu;Khán giả reo;Cả phố ồ;Im phăng phắc;Bình luận viên;Điểm danh;Vọng lại;Cổng cười;Tiếng khách Dẹt',
'Trống, hiệu nhạc ngắn': 'Trống nghỉ;Trống giục;Trống làng;Trống trường;Nhạc hội;Nhạc siêu nhân',
}
AT_CO = {'Vút':'tieng.py (vut)','Phịch':'tieng.py (phich)','Còi bắt quả tang':'tieng.py (coi)','Tích tắc dồn':'tieng.py (tich)'}
AT_MOT = {k:v for v,ks in {'chuông đã có, đổi cao độ':'Ting hòa;Ting nhận lệnh;Ting dấu tốt;Đếm ting ting;Chuông hẹn giờ;Chuông chợ đóng;Chuông cưới','tiếng nảy đã có, kéo dài':'Lò xo boing;Bật lò xo;Bật ra pốp','tiếng soạt đã có, chỉnh lại':'Phong bì sột soạt;Bút sột soạt;Quét sơn','tiếng vút đã có, chỉnh lại':'Bay vèo;Né vèo;Rơi vù;Lườm xoẹt','tiếng còi đã có, chỉnh lại':'Còi trọng tài;Còi trận đấu','tiếng tích đã có, giãn nhịp':'Bộ đếm tích'}.items() for k in ks.split(';')}
NH = """
Phố ngày nhộn nhịp|Mộc cầm, dây gảy, 138 nhịp; nền cho cảnh phố ban ngày|co|tieng.py
Đêm hội lung linh|Đoạn đêm của bài phố, chuông nhẹ, trầm ấm|mot|mới có vài giây, cần đủ một bài
Rượt đuổi cuống cuồng|Trống gõ gỗ, bước chạy dồn, 150 nhịp|lam|
Rón rén bí ẩn|Kèn trầm nhấn từng bước, khoảng lặng dài|lam|
Ấm lòng quán trà|Dương cầm nhỏ, sáo, chậm|lam|
Lớp học tinh nghịch|Đàn gõ, vỗ tay, huýt sáo|lam|
Hội thao rộn ràng|Trống dàn, kèn, reo hò|lam|
Vũ trụ lơ lửng|Tiếng ngân dài, chuông thủy tinh|lam|
Thời cổ trống sáo|Trống da, sáo tre, đàn dây đơn|lam|
Cung điện nến|Đàn phím dây kiểu thế kỷ 18, nhịp ba|lam|
Máy móc lách cách|Tiếng bánh răng thành nhịp, điện tử vui|lam|
Nguy cấp đếm ngược|Tích tắc và trống dồn, lên dần nửa cung|lam|
Cú lật cuối tập|Ba giây: dừng khựng, nốt trầm, xập xình|lam|
"""
GI = """
Giọng kể chuyện|Giọng kênh theo config/default.json, khóa voice. Đọc hết cả lời nhân vật|lam|Tốc độ chủ kênh yêu cầu ngày 30/12: khoảng 1,3 lần, 4,6 tới 4,8 âm tiết mỗi giây tính cả nghỉ
Giọng riêng cho Móp|Trẻ con, lanh lảnh|duyet|AGENTS.md chỉ cho một giọng; muốn thêm phải chủ kênh duyệt
Giọng riêng cho Bà Hậu Sấm|Nữ, to, dồn dập|duyet|như trên
Giọng riêng cho Vua Khệ|Nam, run, hay ngập ngừng|duyet|như trên
Giọng riêng cho Vua Ủ|Nam, trầm, ngái ngủ|duyet|như trên
Giọng riêng cho Xe Lù|Nam, chậm, đều đều|duyet|như trên
Giọng riêng cho Cụ Chéo|Nam già, nói vòng|duyet|như trên
Giọng riêng cho Cô Hậu Tím|Nữ, rõ từng chữ|duyet|như trên
Tiếng bầy Tốt đồng thanh|Ghép nhiều lớp giọng kể, lệch nhịp|duyet|như trên
"""
CH = """
Nhà Tốt Trắng|Nhà cửa|Nhà nhỏ mái chỏm đỏ|co|canh.js (nha)
Nhà Tốt Đen|Nhà cửa|Nhà nhỏ mái chỏm đồng|co|canh.js (nha)
Tháp Xe Trắng|Nhà cửa|Tháp răng cưa có cờ|co|canh.js (nha)
Tháp Xe Đen|Nhà cửa|Tháp răng cưa phe Đen|co|canh.js (nha)
Nhà Mã Trắng|Nhà cửa|Nhà đầu ngựa|co|canh.js (nha)
Nhà Mã Đen|Nhà cửa|Nhà đầu ngựa phe Đen|co|canh.js (nha)
Nhà Tượng Trắng|Nhà cửa|Tháp mái nhọn xẻ rãnh|co|canh.js (nha)
Nhà Tượng Đen|Nhà cửa|Tháp mái nhọn phe Đen|co|canh.js (nha)
Nhà Hậu Trắng|Nhà cửa|Tháp vương miện gai|co|canh.js (nha)
Nhà Hậu Đen|Nhà cửa|Tháp vương miện phe Đen|co|canh.js (nha)
Nhà Vua Trắng|Nhà cửa|Tháp có dấu cộng trên đỉnh|co|canh.js (nha)
Nhà Vua Đen|Nhà cửa|Tháp vua phe Đen|co|canh.js (nha)
Trường Phong Cấp|Nhà cửa|Tòa nhà mái đỏ có biển|co|canh.js (pho)
Cổng chào PHỐ SÁU TƯ|Đồ phố|Hai cột quân cờ, biển đỏ|co|canh.js (tun)
Cột đồng hồ Tích Tắc|Đồ phố|Cột và bệ cho người kể|co|canh.js (pho, hoi)
Sạp chợ|Đồ phố|Mái vải, hàng màu, đổi màu theo tham số|co|canh.js (sap)
Cây phố|Đồ phố|Tán tròn và tán nhọn|co|canh.js (cay)
Cột đèn đường|Đồ phố|Cột thân quân cờ, bóng sáng|co|canh.js (pho)
Dây đèn màu|Đồ phố|Ba dây, đèn năm màu|co|canh.js (hoi)
Hồ vịt|Đồ phố|Hồ tròn, bốn vịt|co|canh.js (pho)
Tàu chéo và đường ray|Đồ phố|Toa đỏ chạy đường chéo|co|canh.js (pho)
Mây và biển mây|Đồ phố|Mây tròn nhiều cỡ|co|canh.js (may)
Khung bàn cờ gỗ|Đồ phố|Viền gỗ khắc a tới h, 1 tới 8|co|canh.js (pho)
Bậc thang xuống quán|Đồ phố|Mười ba bậc gỗ|co|canh.js (pho)
Khiên móp của Móp|Đồ nhân vật|Khiên đồng lõm một góc|co|nv.js (khien)
Kiếm gỗ của Vua Khệ|Đồ nhân vật|Kiếm gỗ nhỏ|co|nv.js (kiemGo)
Trời ngày|Trời, ánh sáng|Nắng ấm, bóng mềm|co|canh.js (nenTroi)
Trời đêm|Trời, ánh sáng|Tím, trăng, sao|co|canh.js (hoi)
Trời hoàng hôn|Trời, ánh sáng|Cam hồng, bóng dài|lam|
Trời mưa|Trời, ánh sáng|Xám xanh, mặt ô bóng nước|lam|
Trời vũ trụ|Trời, ánh sáng|Đen sâu, sao, Trái Đất|lam|
Ánh sáng trong nhà|Trời, ánh sáng|Đèn trần ấm, cửa sổ hắt nắng|mot|quán trà đã có, cần bản cho phòng và lớp
Mặt vui|Nét mặt|Cười mở miệng|co|nv.js (mat)
Mặt ngạc nhiên|Nét mặt|Miệng tròn, mày nhướng|co|nv.js (mat)
Mặt mếu|Nét mặt|Miệng cong xuống|co|nv.js (mat)
Mặt bặm môi|Nét mặt|Cố sức|co|nv.js (mat)
Mặt díp mắt|Nét mặt|Mi mắt sụp|co|nv.js (mat)
Mặt cười ranh|Nét mặt|Miệng cười khép|co|nv.js (mat)
Mặt khóc|Nét mặt|Nước mắt hai dòng|lam|
Mặt giận|Nét mặt|Mày chụm, má phồng|lam|
Mặt hoảng|Nét mặt|Mắt co, miệng gợn|lam|
Mặt nghi ngờ|Nét mặt|Một mày cao một mày thấp|lam|
Mặt xấu hổ|Nét mặt|Má đỏ, mắt nhìn xuống|lam|
Mặt chóng mặt|Nét mặt|Mắt xoắn ốc|lam|
Mặt mê tít|Nét mặt|Mắt hình sao|lam|
Mặt cười gượng|Nét mặt|Răng trắng, mồ hôi|lam|
Nhảy một ô|Động tác|Lấy đà, bay, đáp có nảy|co|dien.js (coc)
Trượt vụt hai ô|Động tác|Ngả người, phanh dụi|co|dien.js (cảnh 3)
Chỉ tay|Động tác|Một tay chỉ thẳng|co|dien.js (cảnh 1)
Giơ tay bắt|Động tác|Tay bật lên, nhún|co|dien.js (cảnh 4)
Uống trà|Động tác|Nâng chén, nhấp|co|dien.js (cảnh 5)
Nâng đồ qua đầu|Động tác|Hai tay, run nhẹ|co|dien.js (cảnh 7)
Vẫy chào|Động tác|Vẫy một tay|co|dien.js (cảnh 2)
Chớp mắt|Động tác|Theo mốc thời gian|co|dien.js (chop)
Nhảy chữ L|Động tác|Bay vòng cung hai ô rồi rẽ một|lam|
Lướt chéo|Động tác|Nghiêng người, trượt chéo|lam|
Phi hết phố|Động tác|Bà Hậu lao, phanh khói|lam|
Bế người khác|Động tác|Hai tay ôm đế, lặc lè|lam|
Ôm nhau|Động tác|Áp má, lắc lư|lam|
Ngã ngửa|Động tác|Đế chổng lên, lăn nửa vòng|lam|
Lộn ngược|Động tác|Xoay đầu xuống đất|lam|
Run cầm cập|Động tác|Rung nhanh, răng va|lam|
Khóc ré|Động tác|Nước mắt vòi|lam|
Cười lăn|Động tác|Lăn trên đế|lam|
Ngáp|Động tác|Miệng mở to dần|lam|
Ngủ gật|Động tác|Gục rồi giật dậy|mot|mắt nhắm đã có, thiếu gục đầu
Hắt hơi|Động tác|Ngửa ra, bật tới|lam|
Gật và lắc đầu|Động tác|Hai nhịp|lam|
Quay đầu một vòng|Động tác|Đầu xoay trên thân|lam|
Kéo, đẩy|Động tác|Ngả người, đế trượt|lam|
Rơi từ trên xuống|Động tác|Bẹp rồi bật lại|lam|
Lơ lửng|Động tác|Trôi, xoay chậm|lam|
Xếp hàng nhích|Động tác|Từng người nhích một|lam|
Vỗ tay|Động tác|Hai tay ngắn cố với|lam|
Nhép miệng theo giọng|Hệ thống dựng|Độ mở miệng theo độ lớn giọng|co|dien.js (E)
Nén giãn khi nhảy|Hệ thống dựng|Thân bẹp và kéo dài|co|dien.js (bd)
Máy quay có quán tính|Hệ thống dựng|Đẩy, lia, rung khi va|co|dien.js (cam)
Dựng nhiều lượt|Hệ thống dựng|Bóng mềm, khử răng cưa, nhòe chuyển động|co|phim.js
Hậu kỳ màu|Hệ thống dựng|Tông màu, tỏa sáng, tối góc|co|phim.html
Phụ đề từng từ|Hệ thống dựng|Từ đang đọc đổi màu, giữ vùng an toàn|co|phim.js
Nhãn chữ bật|Hệ thống dựng|Chữ lớn nảy theo tiếng|co|phim.js
Biển chữ tự sinh|Hệ thống dựng|Gõ chữ là ra biển|co|canh.js (chuBang)
Kiểm khớp tiếng và hình|Hệ thống dựng|Mốc giờ lấy từ giọng thật|co|tieng.py
Kiểm lỗi tự động cả tập|Hệ thống dựng|Khung đen, chữ tràn, độ lớn tiếng|lam|
Chạy song song nhiều máy|Hệ thống dựng|Chia cảnh cho GitHub Actions dựng|lam|
Khung mở tập|Khung tập|Dưới một giây: cạch một cái rồi vào câu móc|lam|
Bàn 2D "ngoài đời thật"|Khung tập|Bàn cờ phẳng minh họa luật thật, 5 tới 8 giây|lam|
Thẻ mời đăng ký|Khung tập|Gắn vào truyện, 2 giây|lam|
Khung câu hỏi bình luận|Khung tập|Nhân vật giơ bảng câu hỏi|lam|
Mẫu ảnh bìa dọc|Khung tập|Một mặt cận, một vật lạ, tối đa bốn chữ|mot|đã có một bìa mẫu cho tập 1
"""
MUON_DC = dict(x.split('=') for x in 'Gương đứng=DO124;Gương lớn giữa phố=DO124;Gương tay=DO124;Xe buýt phố=DO078;Ghế đá=DO001;Con vẹt=SV015;Bánh mì=DC175;Giỏ bánh mì=DC175;Bánh sinh nhật=DC040;Máy chụp ảnh=DC095;Tủ quần áo=DO036;Đơn xin nghỉ=BDC-859;Biển số nhà lật=DC089;Điện thoại ống loa=DC157;Điện thoại phố=DC157;Bát phở=DC179;Bát canh=DC179;Bát cháo=DC179;Bát bún=DC242;Loa giấy=DC133;Bản đồ ngõ trốn=DC064;Bản đồ ghép=DC064;Bản đồ 64 nhà=DC064;Bồn tắm=DO145;Vương miện=DC033;Nồi canh=DC123;Bàn trà nửa sáng nửa tối=DO015;Đèn giao thông phố=DO086;Xô nước=DC104;Xe kem=DC154;Quả bóng=DC042;Mâm cơm=DC038;Nút bấm giờ=DC007;Đồng hồ cát lớn=BDC-081;Bàn chải=DC106;Kiệu rước=DC211;Con dê=BDC-435;Hộp thư=BDC-238;Xe cứu hộ=BDC-767;Xe cứu hỏa=BDC-767;Còi trọng tài=DC158;Mặt nạ trộm=BDC-327;Dây phơi=DO020;Ghế tiệc=DO095;Sơ đồ chỗ ngồi=BDC-184;Bảng luật chữ nhỏ=BDC-271;Bảng luật mới=BDC-271;Kính lúp=BDC-213;Đĩa bay=BDC-406;Số thứ tự=BDC-618;Nồi lẩu=BDC-361;La bàn=DC056;Lò nướng=DO175;Lò bánh=DO175;Chăn bọc đồ=DO031;Chăn bông=DO031;Bảng điểm nổi=BSC-058;Cuộn dây=DC054;Băng dính miệng=BDC-134;Hàng rào gỗ=DO010;Dấu chấm than nổi=DC597;Màn hình quảng cáo=BSC-071;Đèn pin=DC001;Chim sẻ=SV040;Rèm cửa=BDC-763;Chìa khóa=DC214;Nồi cơm sôi=DO059;Áo mưa=DC035;Ghế gỗ quán=DO054;Ghế dời=DO054;Ghế nghỉ=DC461;Xô sơn=DC151;Thước dây=BDC-059;Hóa đơn=DC118;Hộp đồ nghề=DO114;Bàn ghế lớp=DO027;Bài kiểm tra=DC003;Bút đỏ=BDC-094;Cầu thang=DC182;Phấn vẽ=DC028;Quạt trần=DO028;Quạt nan=DC208;Quạt công nghiệp=DO016;Cửa kính vỡ=DC505;Cột cờ=DO050;Thùng rác=DO007;Bút chì=DC107;Cổng trường khóa=DO049;Ô che mưa=DC002;Vở ô bàn cờ=BDC-002;Giấy mời phụ huynh=DC009;Huy chương=DC196;Cúp=DC081;Bình tưới=DC070;Dây kéo co=DC008;Cối xay đu quay=DC074;Núi đồ thất lạc=DO189;Thực đơn hội=BSC-043;Hai mươi bàn cờ nhỏ=BSC-063;Bảng tỉ số=DO074;Bảy vịt con=BSV-004;Đèn dầu=DO062;Danh sách điểm danh=BDC-850;Mạng nhện=DO117;Thư mời=DC280;Kính râm=BDC-348;Dây buộc giường=DC024;Hộp quà nơ đỏ=DC039;Chổi=DC079;Tổ chim=BSC-050;Đôi giày thẳng=BDC-136;Đôi giày chéo=BDC-136;Cờ cổ vũ=BDC-048;Thang gấp=DO196;Khăn trải bàn=DC378;Dốc phố=BC003'.split(';'))
MUON_HU = dict(x.split('=') for x in 'Pháo giấy=HU019;Nổ pháo giấy=HU019;Lốc sáng biến hình=HU020;Khói biến hình=HU064;Mưa=HU004;Sương mù=HU010;Bong bóng ngủ Zzz=HU015;Nhà trượt đổi chỗ=BFX-108;Sóng âm hai phía=HU002;Vòng tròn âm thanh=HU002;Tua nhanh=HU007;Tua ngược=BFX-038;Mặt gương gợn sóng=HU041;Đổi màu loang=HU012;Tan thành ánh sáng=HU159;Số giờ trên đầu=BFX-037;Bộ đếm trên đầu=BFX-037;Hào quang=HU057;Bụi hắt hơi=HU212;Tia lửa ghép=HU101;Mặt trời giật lùi=HU214;Mép phố gợn sóng=BFX-112;Đèn báo động đỏ=HU091;Lửa hoạt hình=HU017;Tia sáng đĩa bay=BFX-157;Đèn rọi=BFX-035;Số điểm bay lên=HU186;Dấu bật trên đầu=DC597;Hơi nóng rung=HU135;Bảng tường thuật=BFX-119;Đồ bay vòng=HU148;Bóng mờ trong suốt=HU213;Đường nối sáng=HU160;Xẹp như bóng=HU136;Ánh hoàng hôn=BMD-200;Cờ trắng bật lên=BFX-003;Ánh trăng=BFX-144'.split(';'))
MUON_AT = dict(x.split('=') for x in 'Vẹt nhại=AT089;Phong bì sột soạt=AT160;Bút sột soạt=AT160;Điện thoại reo=AT153;Chạy lạch bạch=BAT-123;Tua băng=AT345;Biến hình=AT041;Ngựa hí=BAT-190;Chen lấn=AT356;Dế đêm=BAT-103;Đất rung=AT044;Gà gáy=BAT-301;Mở cửa hàng=AT149;Cửa mở két=AT149;Mưa rơi=AT014;Cửa sập=AT150;Ghế kéo=BAT-075;Bộ đàm rè=AT249;Bùm pháo giấy=AT037;Đĩa bay ù ù=AT280;Im phăng phắc=BAT-098;Robot nói=AT205;Máy tính tít=BAT-049;Còi xe dồn=BAT-181;Bước chân đế gỗ=AT147;Bước chân lạ=AT147;Bình luận viên=BAT-132;Gió thổi mũ=AT021;Gió thổi rơm=AT021;Gió hú nhẹ=AT021;Trống trường=AT154;Trống giục=AT164;Khóa cạch=BAT-048;Ngáy=AT142;Sấm xa=AT074;Thở phào=BAT-226;Khán giả reo=BAT-067;Cả phố ồ=AT144;Nhạc hội=AT135;Gõ cửa cộc=AT151;Vịt kêu quéc=AT081;Đổ vỡ loảng xoảng=AT328;Xoong nồi đổ=AT328;Nhạc siêu nhân=AT223;Răng đánh cầm cập=AT373;Hắt xì=AT344;Lửa tí tách=AT035;Xì hơi=BAT-283;Máy in người=AT295;Búa gõ=BAT-204;Thông báo dồn=AT388;Nước nhỏ giọt=BAT-061;Đếm ngược=AT247'.split(';'))
GAN = {2:'Bông 160 (cả phố dính thành dây): tránh cảnh nối đuôi',4:'Bông 028 (quân cờ ngáp bỏ đi ngủ), Bông 161 (ngáp lây)',7:'Bông dài 061 (cả ngõ đổi nhà)',12:'Bông 099 (đội vương miện)',17:'Bông 123 (voi biến thành quạt)',18:'Bông dài 077 (to gấp đôi vì khoe)',19:'Bông 183 (gương soi chậm)',20:'Bông 062 (gọi một tiếng thêm một bà)',28:'Bông 014, 023 (lặp và lùi thời gian)',35:'Bông dài 086 (nhà trên trạm vũ trụ)',40:'Bông 145 (bùng binh xoay)',42:'Bi 026 (tóc mọc theo điểm)',44:'Bông dài 057 (chỉ được nói câu hỏi)',45:'Bông 085 (kêu gì hóa nấy)',59:'Bông 178 (cả quán mất màu)',74:'Bông 078 (kéo co mất vạch)',79:'Bông 059 (cửa chỉ mở khi trả lời sai)',80:'Bông 015, 118 (đàn vịt)'}
