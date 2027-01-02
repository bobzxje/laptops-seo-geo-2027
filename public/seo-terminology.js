'use strict';
/* ============================================================================
   FAST MARKETING — Centralized SEO & GEO Terminology Dictionary (Display Layer)
   Chỉ chuẩn hóa nhãn hiển thị, tiêu đề, trạng thái và mô tả chuyên môn SEO.
   KHÔNG thay đổi enum dữ liệu gốc, công thức KPI, ID hay route ứng dụng.
   ============================================================================ */
(function(root){
 const PAGES={
  overview:'Tổng quan',
  tracking:'Tracking KPI',
  structure:'Cấu trúc web',
  content:'Content & Link',
  share:'Thị phần',
  ai:'GEO',
  aioKeys:'AI Overviews',
  masterplan:'Roadmap SEO',
  monthly:'Plan SEO tháng',
  plan:'Action Plan',
  report:'Kinh doanh',
  year:'Ngân sách'
 };

 // Map internal AIO data enums (from Google Sheet / FastGEO) -> FAST Marketing display labels
 const AIO_LABEL={
  'Cả hai':'Nhắc tên và trích dẫn',
  'Trích':'Chỉ trích dẫn website',
  'Nhắc':'Chỉ nhắc tên thương hiệu',
  'Chỉ AIO':'Chưa xuất hiện',
  'Không AIO':'Không có AI Overviews',
  'Chưa đo':'Chưa có dữ liệu',
  '':'Chưa có dữ liệu'
 };
 const AIO_SHORT={
  'Cả hai':'Đủ 2',
  'Trích':'Trích',
  'Nhắc':'Nhắc',
  'Chỉ AIO':'Chưa',
  'Không AIO':'Không AIO',
  '':'Chưa đo'
 };

 // Map internal Task Status enums (preserved for Google Sheet sync) -> display labels
 const TASK_STATUS_LABEL={
  'Xong':'Hoàn thành',
  'Done':'Hoàn thành',
  'Hoàn thành':'Hoàn thành',
  'Đang làm':'Đang triển khai',
  'Đang triển khai':'Đang triển khai',
  'Tạm dừng':'Chờ xử lý',
  'Pending':'Chờ xử lý',
  'Chờ xử lý':'Chờ xử lý',
  'Chưa làm':'Chưa triển khai',
  'Chưa triển khai':'Chưa triển khai',
  'Chưa cập nhật':'Chưa có dữ liệu'
 };

 // Map internal Cannibalization / URL mismatch classifications -> FAST Marketing display labels
 const CANN_TYPE_LABEL={
  'Wrong Ranking URL':'Từ khóa lên sai URL',
  'Suspected Cannibalization':'Nghi ngờ Cannibalization',
  'Confirmed Cannibalization':'Đã xác định Cannibalization',
  'URL Alternation':'Biến động URL lên Top',
  'Search Intent Mismatch':'Nội dung chưa phù hợp Search Intent'
 };

 // Standardized SEO/GEO tooltips written in FAST Marketing SEO Manager tone
 const GLOSSARY={
  sov:[
   'Thị phần tìm kiếm (SOV theo Volume)',
   'Tính bằng tổng Volume của các từ khóa đạt Top chia cho tổng Volume toàn bộ danh sách theo dõi. Chỉ số này phản ánh độ phủ theo lượng tìm kiếm, không phải thị phần Organic Traffic hay doanh thu thực tế.'
  ],
  kpi46:[
   'Từ khóa KPI thúc đẩy (46 từ khóa)',
   '46 từ khóa thương mại trọng tâm của ThinkPad và Dell có Volume lớn, nhu cầu mua cao, được cam kết thúc đẩy vào Top 3 trong năm 2027.'
  ],
  aio:[
   'Tỷ lệ xuất hiện trên AI Overviews (250 từ khóa)',
   'Theo dõi trên bộ 250 từ khóa Google Search gồm: tỷ lệ có AI Overviews, tỷ lệ xuất hiện, AI nhắc tên thương hiệu, AI trích dẫn website và nhóm chưa có mặt. Tách riêng với bộ 20 Prompt GEO.'
  ],
  geo:[
   'Tỷ lệ xuất hiện theo bộ Prompt GEO',
   'Đo tần suất LAPTOPS.VN được nhắc tên hoặc trích dẫn website trên Google AI Overviews, AI Mode và ChatGPT cho 20 Prompt KPI. Không so sánh trực tiếp với kết quả AI Overviews trên bộ 250 từ khóa.'
  ],
  cannibal:[
   'Từ khóa lên sai URL & Cannibalization',
   'Không mặc định mọi từ khóa lên khác URL đích đều là Cannibalization. Hệ thống phân loại theo bằng chứng thực tế: Từ khóa lên sai URL, Nghi ngờ Cannibalization, Đã xác định Cannibalization, Biến động URL lên Top và Nội dung chưa phù hợp Search Intent.'
  ],
  quickwin:[
   'Điểm ưu tiên SEO (Thang 100 điểm)',
   'Chấm điểm mức độ ưu tiên xử lý theo 6 tiêu chí: Search Volume (20đ), Khả năng cải thiện thứ hạng (20đ), Mức độ quan trọng KPI (25đ), Search Intent (15đ), Tình trạng URL đích (10đ) và Mức độ khả thi triển khai (10đ). Từ khóa thiếu dữ liệu thành phần sẽ được gắn dấu cảnh báo, không tự điền giá trị giả.'
  ],
  doneTask:[
   'Tiến độ triển khai (% hoàn thành công việc)',
   'Phản ánh tỷ lệ hạng mục Action Plan đã hoàn thành. Hoàn thành công việc không đồng nghĩa với đạt KPI thứ hạng — hiệu quả SEO cần đối chiếu tại kỳ đo Ranking sau triển khai.'
  ]
 };

 const WEIGHT_LABELS={
  sv:'Search Volume',
  rank:'Khả năng cải thiện thứ hạng',
  kpi:'Mức độ quan trọng KPI',
  intent:'Search Intent',
  lp:'Tình trạng URL đích',
  feasibility:'Mức độ khả thi triển khai'
 };

 const API={
  PAGES,
  AIO_LABEL,
  AIO_SHORT,
  TASK_STATUS_LABEL,
  CANN_TYPE_LABEL,
  GLOSSARY,
  WEIGHT_LABELS,
  aioLabel:v=>Object.hasOwn(AIO_LABEL,String(v??''))?AIO_LABEL[String(v??'')]:String(v||'Chưa có dữ liệu'),
  aioShort:v=>Object.hasOwn(AIO_SHORT,String(v??''))?AIO_SHORT[String(v??'')]:String(v||'Chưa đo'),
  taskStatusLabel:v=>Object.hasOwn(TASK_STATUS_LABEL,String(v??''))?TASK_STATUS_LABEL[String(v??'')]:String(v||'Chưa triển khai'),
  cannTypeLabel:v=>CANN_TYPE_LABEL[String(v||'')]||String(v||'Từ khóa lên sai URL'),
  rankStateLabel:v=>String(v||'').toLowerCase()==='n/a'?'Ngoài Top 30':(v===''||v==null?'Chưa có dữ liệu':String(v))
 };

 if(typeof module!=='undefined'&&module.exports)module.exports=API;
 if(root)root.SEO_TERMINOLOGY=API;
 if(typeof globalThis!=='undefined')globalThis.SEO_TERMINOLOGY=API;
})(typeof window!=='undefined'?window:globalThis);
