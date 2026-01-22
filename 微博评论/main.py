import requests
import pandas as pd
import json
import time
import random
import jieba
from wordcloud import WordCloud
import matplotlib.pyplot as plt
from collections import Counter
import re


import matplotlib.pyplot as plt
import matplotlib

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# 1. 爬取微博评论数据
def fetch_weibo_comments(weibo_id, max_pages=5, cookies=None, headers=None):
    """
    爬取指定微博的评论
    :param weibo_id: 微博ID (例如: 5256703153276803)
    :param max_pages: 最大爬取页数
    :param cookies: 你的微博Cookie字符串
    :param headers: 请求头
    :return: 评论数据列表
    """
    base_url = "https://weibo.com/ajax/statuses/buildComments"
    comments_data = []

    # 默认请求头
    default_headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'zh-CN,zh;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'Referer': f'https://weibo.com/2656274875/{weibo_id}',
        'X-Requested-With': 'XMLHttpRequest',
    }

    if headers:
        default_headers.update(headers)

    # 使用你提供的最新Cookie（已修复）
    YOUR_COOKIE = "SCF=AmGiSr2x7pxsDyvNJ-i6A-oDenHvALAS1bNlx8lwbzOjsNOERm4TBusw3ue4xAK0DwSYpsQO_Gmf3cxexB39dzM.; SUBP=0033WrSXqPxfM725Ws9jqgMF55529P9D9WW81hHNFmzksHh_qhKH9DQD5NHD95Q4eKBXeK2NShBfWs4DqcjMi--NiK.Xi-2Ri--ciKnRi-zN1K2XSh2pS0BXSBtt; SINAGLOBAL=4463440025659.998.1768803189263; SUB=_2A25EaZ7xDeRhGe9P71YQ8SnIzzmIHXVnBp45rDV8PUNbmtANLXfSkW1NdIavEBqaqdbvsQc81EHMoRqBvRl9G8F9; ALF=02_1771404193; _s_tentry=cn.bing.com; Apache=3331733598647.9214.1768897245088; ULV=1768897245089:3:3:3:3331733598647.9214.1768897245088:1768812129928; XSRF-TOKEN=PL2FLJ8OsIpTE2DvntqD0T8C; UOR=,,zhidao.baidu.com; WBPSESS=uf0AkUGiFbDqMktmuvg85BNnUubD9kRD22M_KWrpofEyi4L-r_5inMrVqEUXILHYay3tKfrOCSTav8axPeAdF2rt_r4L01QZo5RlLIJd7HJJq7FZzj9klmLEMgGsBRHU_PJWjj-WYb9rtmLUHZNXDw=="

    # 如果传入cookies参数，则使用传入的
    if cookies:
        YOUR_COOKIE = cookies

    # 将Cookie字符串转换为字典
    cookies_dict = {}
    try:
        for item in YOUR_COOKIE.split('; '):
            if '=' in item:
                key, value = item.split('=', 1)
                cookies_dict[key.strip()] = value.strip()
    except Exception as e:
        print(f"Cookie解析错误: {e}")
        return []

    max_id = 0
    for page in range(1, max_pages + 1):
        print(f"正在爬取第 {page} 页评论...")

        params = {
            'is_reload': 1,
            'id': weibo_id,
            'is_show_bulletin': 2,
            'is_mix': 0,
            'count': 20,
            'max_id': max_id,
            'fetch_level': 0,
            'locale': 'zh-CN',
            'uid': 2656274875  # 添加博主ID参数
        }

        try:
            response = requests.get(
                base_url,
                params=params,
                headers=default_headers,
                cookies=cookies_dict,
                timeout=15
            )

            print(f"状态码: {response.status_code}")
            print(f"请求URL: {response.url}")

            if response.status_code == 200:
                data = response.json()
                comments = data.get('data', [])

                if not comments:
                    print("没有更多评论了。")
                    break

                print(f"本页获取到 {len(comments)} 条评论")

                for comment in comments:
                    user_info = comment.get('user', {})
                    comment_info = {
                        'comment_id': comment.get('id'),
                        'created_at': comment.get('created_at'),
                        'text_raw': comment.get('text_raw', ''),
                        'like_counts': comment.get('like_counts', 0),
                        'total_number': comment.get('total_number', 0),
                        'user_screen_name': user_info.get('screen_name', ''),
                        'user_gender': user_info.get('gender', ''),
                        'user_location': user_info.get('location', ''),
                        'user_followers_count': user_info.get('followers_count', 0),
                        'source': comment.get('source', '')
                    }
                    comments_data.append(comment_info)

                # 更新max_id用于翻页
                max_id = data.get('max_id', 0)
                if max_id == 0:
                    print("已到达最后一页")
                    break

                # 随机延迟，避免请求过快
                time.sleep(random.uniform(1, 2))

            elif response.status_code == 400:
                print("400错误：请求参数错误或Cookie过期")
                print("尝试使用简化参数重试...")
                # 尝试简化参数重试
                simple_params = {
                    'id': weibo_id,
                    'count': 10,
                    'uid': 2656274875
                }
                simple_response = requests.get(base_url, params=simple_params,
                                               headers=default_headers, cookies=cookies_dict)
                print(f"简化请求状态码: {simple_response.status_code}")
                break

            elif response.status_code == 403:
                print("403错误：Cookie已过期或被拒绝访问")
                print("请重新登录微博获取新的Cookie")
                break

            else:
                print(f"请求失败，状态码: {response.status_code}")
                print(f"响应内容: {response.text[:200]}")
                break

        except Exception as e:
            print(f"爬取过程中出现错误: {e}")
            break

    print(f"共爬取到 {len(comments_data)} 条评论。")
    return comments_data


# 2. 数据清洗和预处理
def clean_comment_data(comments_df):
    """清洗评论数据"""
    if comments_df.empty:
        return comments_df

    # 复制数据，避免修改原始数据
    df = comments_df.copy()

    # 处理缺失值
    df['user_location'].fillna('未知', inplace=True)
    df['user_gender'].replace({'m': '男', 'f': '女', '': '未知'}, inplace=True)

    # 清理评论文本：移除表情符号、特殊字符等
    def clean_text(text):
        if not isinstance(text, str):
            return ''
        # 移除微博表情 [xxx]
        text = re.sub(r'\[.*?\]', '', text)
        # 移除URL
        text = re.sub(r'http\S+', '', text)
        # 移除特殊字符和空格
        text = re.sub(r'[^\w\u4e00-\u9fff]', ' ', text)
        return text.strip()

    df['cleaned_text'] = df['text_raw'].apply(clean_text)

    # 提取省份/城市信息（简单处理）
    def extract_province(location):
        if location == '未知' or not isinstance(location, str):
            return '未知'
        # 匹配常见省份/直辖市
        provinces = ['北京', '上海', '天津', '重庆', '河北', '山西', '辽宁', '吉林', '黑龙江',
                     '江苏', '浙江', '安徽', '福建', '江西', '山东', '河南', '湖北', '湖南',
                     '广东', '海南', '四川', '贵州', '云南', '陕西', '甘肃', '青海', '台湾',
                     '内蒙古', '广西', '西藏', '宁夏', '新疆', '香港', '澳门']
        for prov in provinces:
            if prov in location:
                return prov
        return location[:2] if len(location) >= 2 else location

    df['province'] = df['user_location'].apply(extract_province)

    return df


# 3. 生成可视化图表
def create_visualizations(df, weibo_id):
    """创建所有可视化图表"""
    if df.empty:
        print("没有数据可可视化。")
        return

    # 设置中文字体（根据系统调整）
    try:
        # Windows系统
        font_path = 'C:/Windows/Fonts/simhei.ttf'
        # 或者尝试其他字体
        # font_path = 'C:/Windows/Fonts/msyh.ttc'  # 微软雅黑
    except:
        font_path = None
        print("警告：未找到中文字体，图表可能出现乱码")

    # 创建画布
    plt.figure(figsize=(16, 10))

    # 1. 评论地区分布饼状图
    plt.subplot(2, 2, 1)
    location_counts = df['province'].value_counts()

    # 只显示前8个地区，其他归为"其他"
    if len(location_counts) > 8:
        top_locations = location_counts.head(8).copy()
        other_count = location_counts[8:].sum()
        top_locations['其他'] = other_count
    else:
        top_locations = location_counts

    # 确保至少有一个数据点
    if len(top_locations) == 0:
        top_locations = pd.Series(['无数据'], index=['无数据'])

    colors = plt.cm.Set3(range(len(top_locations)))
    wedges, texts, autotexts = plt.pie(top_locations.values, labels=top_locations.index,
                                       autopct='%1.1f%%', colors=colors, startangle=90)
    plt.title(f'微博评论地区分布 (共{len(df)}条评论)', fontsize=14, pad=20)
    plt.setp(autotexts, size=10, weight="bold")

    # 2. 性别分布饼状图
    plt.subplot(2, 2, 2)
    gender_counts = df['user_gender'].value_counts()
    if len(gender_counts) == 0:
        gender_counts = pd.Series([1], index=['无数据'])

    gender_labels = gender_counts.index.tolist()
    gender_values = gender_counts.values.tolist()

    gender_colors = ['#FF9999', '#66B2FF', '#99FF99']
    wedges2, texts2, autotexts2 = plt.pie(gender_values, labels=gender_labels,
                                          autopct='%1.1f%%', colors=gender_colors[:len(gender_values)],
                                          startangle=90)
    plt.title('评论用户性别分布', fontsize=14, pad=20)
    plt.setp(autotexts2, size=10, weight="bold")

    # 3. 高频词云图
    plt.subplot(2, 2, 3)
    # 合并所有评论
    all_text = ' '.join(df['cleaned_text'].dropna().tolist())

    if all_text.strip():
        # 使用jieba分词
        words = jieba.lcut(all_text)
        # 过滤停用词和单字
        filtered_words = [word for word in words if len(word) > 1 and word not in [' ', '...', '..']]

        if filtered_words:
            # 统计词频
            word_counts = Counter(filtered_words)
            top_words = dict(word_counts.most_common(100))

            # 生成词云
            if font_path:
                wordcloud = WordCloud(
                    font_path=font_path,
                    width=800, height=600,
                    background_color='white',
                    max_words=200,
                    max_font_size=150,
                    random_state=42,
                    colormap='viridis'
                ).generate_from_frequencies(top_words)
            else:
                wordcloud = WordCloud(
                    width=800, height=600,
                    background_color='white',
                    max_words=200,
                    max_font_size=150,
                    random_state=42,
                    colormap='viridis'
                ).generate_from_frequencies(top_words)

            plt.imshow(wordcloud, interpolation='bilinear')
            plt.axis('off')
            plt.title('评论高频词云图', fontsize=14, pad=20)
        else:
            plt.text(0.5, 0.5, '无有效文本数据', ha='center', va='center', fontsize=12)
            plt.axis('off')
    else:
        plt.text(0.5, 0.5, '无有效文本数据', ha='center', va='center', fontsize=12)
        plt.axis('off')

    # 4. 点赞数分布直方图
    plt.subplot(2, 2, 4)
    like_data = df['like_counts']
    if like_data.max() > 0 and len(like_data) > 0:
        # 去除极端值
        if len(like_data) > 10:
            q95 = like_data.quantile(0.95)
            filtered_likes = like_data[like_data <= q95]
        else:
            filtered_likes = like_data

        plt.hist(filtered_likes, bins=min(20, len(filtered_likes)),
                 edgecolor='black', alpha=0.7, color='orange')
        plt.xlabel('点赞数')
        plt.ylabel('评论数量')
        plt.title('评论点赞数分布', fontsize=14, pad=20)
        plt.grid(True, alpha=0.3)
    else:
        plt.text(0.5, 0.5, '无点赞数据', ha='center', va='center', fontsize=12)
        plt.axis('off')

    plt.suptitle(f'微博ID: {weibo_id} 评论数据分析', fontsize=16, y=0.98)
    plt.tight_layout()

    # 保存图片
    filename = f'weibo_comments_analysis_{weibo_id}_{time.strftime("%Y%m%d_%H%M%S")}.png'
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    print(f"可视化图表已保存为: {filename}")
    plt.show()

    return filename


# 4. 备选方案：移动端API爬取
def fetch_mobile_comments(weibo_id):
    """使用移动端接口获取评论（不需要Cookie）"""
    print("尝试使用移动端API...")
    url = "https://m.weibo.cn/comments/hotflow"

    headers = {
        'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15',
        'Referer': f'https://m.weibo.cn/detail/{weibo_id}',
        'X-Requested-With': 'XMLHttpRequest',
    }

    params = {
        'id': weibo_id,
        'mid': weibo_id,
        'max_id_type': 0,
        'count': 50
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)

        if response.status_code == 200:
            data = response.json()
            if data.get('ok') == 1:
                comments = data.get('data', {}).get('data', [])
                comments_data = []

                for comment in comments:
                    user = comment.get('user', {})
                    comments_data.append({
                        'comment_id': comment.get('id'),
                        'created_at': comment.get('created_at', ''),
                        'text_raw': comment.get('text', ''),
                        'like_counts': comment.get('like_count', 0),
                        'total_number': comment.get('total_number', 0),
                        'user_screen_name': user.get('screen_name', ''),
                        'user_gender': '男' if user.get('gender') == 'm' else '女' if user.get(
                            'gender') == 'f' else '未知',
                        'user_location': user.get('location', '未知'),
                        'user_followers_count': user.get('followers_count', 0),
                        'source': '移动端'
                    })

                print(f"移动端API获取到 {len(comments_data)} 条评论")
                return comments_data
            else:
                print(f"移动端API返回错误: {data}")
        else:
            print(f"移动端请求失败: {response.status_code}")

    except Exception as e:
        print(f"移动端API请求异常: {e}")

    return []


# 5. 主函数
def main():
    """主执行函数"""
    print("=== 微博评论数据爬取与可视化分析 ===")

    # 配置参数
    WEIBO_ID = "5256703153276803"
    MAX_PAGES = 3

    # 使用你提供的最新Cookie
    YOUR_COOKIE = "SCF=AmGiSr2x7pxsDyvNJ-i6A-oDenHvALAS1bNlx8lwbzOjsNOERm4TBusw3ue4xAK0DwSYpsQO_Gmf3cxexB39dzM.; SUBP=0033WrSXqPxfM725Ws9jqgMF55529P9D9WW81hHNFmzksHh_qhKH9DQD5NHD95Q4eKBXeK2NShBfWs4DqcjMi--NiK.Xi-2Ri--ciKnRi-zN1K2XSh2pS0BXSBtt; SINAGLOBAL=4463440025659.998.1768803189263; SUB=_2A25EaZ7xDeRhGe9P71YQ8SnIzzmIHXVnBp45rDV8PUNbmtANLXfSkW1NdIavEBqaqdbvsQc81EHMoRqBvRl9G8F9; ALF=02_1771404193; _s_tentry=cn.bing.com; Apache=3331733598647.9214.1768897245088; ULV=1768897245089:3:3:3:3331733598647.9214.1768897245088:1768812129928; XSRF-TOKEN=PL2FLJ8OsIpTE2DvntqD0T8C; UOR=,,zhidao.baidu.com; WBPSESS=uf0AkUGiFbDqMktmuvg85BNnUubD9kRD22M_KWrpofEyi4L-r_5inMrVqEUXILHYay3tKfrOCSTav8axPeAdF2rt_r4L01QZo5RlLIJd7HJJq7FZzj9klmLEMgGsBRHU_PJWjj-WYb9rtmLUHZNXDw=="

    # 自定义请求头
    custom_headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }

    # 步骤1: 尝试使用网页端API爬取数据
    print(f"\n开始爬取微博 {WEIBO_ID} 的评论...")
    comments_list = fetch_weibo_comments(
        weibo_id=WEIBO_ID,
        max_pages=MAX_PAGES,
        cookies=YOUR_COOKIE,
        headers=custom_headers
    )

    # 如果网页端API失败，尝试移动端API
    if not comments_list:
        print("\n网页端API爬取失败，尝试移动端API...")
        comments_list = fetch_mobile_comments(WEIBO_ID)

    if not comments_list:
        print("\n 所有爬取方法都失败了，请检查：")
        print("1. Cookie是否已过期（重新登录微博获取新Cookie）")
        print("2. 微博ID是否正确")
        print("3. 网络连接是否正常")
        print("\n 建议：")
        print("- 重新登录微博，获取最新的Cookie")
        print("- 使用移动端API可能需要关注微博或评论开放权限")
        return

    # 步骤2: 转换为DataFrame并清洗
    df_raw = pd.DataFrame(comments_list)
    print(f"\n成功爬取到 {len(df_raw)} 条评论")
    print("\n原始数据预览:")
    print(df_raw.head())
    print(f"\n数据形状: {df_raw.shape}")

    # 保存原始数据
    raw_filename = f'weibo_comments_raw_{WEIBO_ID}.csv'
    df_raw.to_csv(raw_filename, index=False, encoding='utf-8-sig')
    print(f"原始数据已保存为: {raw_filename}")

    # 数据清洗
    df_clean = clean_comment_data(df_raw)

    # 步骤3: 数据概览
    print("\n=== 数据概览 ===")
    print(f"总评论数: {len(df_clean)}")
    print(f"性别分布:\n{df_clean['user_gender'].value_counts()}")
    print(f"地区分布 (前10):\n{df_clean['province'].value_counts().head(10)}")
    print(f"平均点赞数: {df_clean['like_counts'].mean():.2f}")
    print(f"总点赞数: {df_clean['like_counts'].sum()}")

    # 步骤4: 生成可视化图表
    print("\n正在生成可视化图表...")
    try:
        create_visualizations(df_clean, WEIBO_ID)
    except Exception as e:
        print(f"生成可视化图表时出错: {e}")
        print("尝试生成简化的可视化...")

        # 简化的可视化
        if not df_clean.empty:
            plt.figure(figsize=(12, 8))

            # 性别分布饼图
            plt.subplot(2, 2, 1)
            gender_counts = df_clean['user_gender'].value_counts()
            plt.pie(gender_counts.values, labels=gender_counts.index, autopct='%1.1f%%')
            plt.title('性别分布')

            # 地区分布柱状图
            plt.subplot(2, 2, 2)
            location_counts = df_clean['province'].value_counts().head(10)
            plt.bar(location_counts.index, location_counts.values)
            plt.title('地区分布(前10)')
            plt.xticks(rotation=45)

            plt.tight_layout()
            plt.savefig(f'simple_analysis_{WEIBO_ID}.png')
            plt.show()
            print("简化版可视化图表已保存")

    # 步骤5: 保存清洗后的数据
    clean_filename = f'weibo_comments_clean_{WEIBO_ID}.csv'
    df_clean.to_csv(clean_filename, index=False, encoding='utf-8-sig')
    print(f"清洗后的数据已保存为: {clean_filename}")

    print("\n=== 分析完成 ===")
    print(f" 共分析 {len(df_clean)} 条评论")
    print(" 已生成图表:")
    print("1. 评论地区分布饼状图")
    print("2. 性别分布饼状图")
    print("3. 高频词云图")
    print("4. 点赞数分布直方图")


# 运行主程序
if __name__ == "__main__":
    main()