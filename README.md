如果需要复现代码的话，请按照下面的步骤进行：
1. 使用python 3.9
2. 下载桌面版neo4j数据库，将代码中和数据库相关的内容修改，改成自己的配置
3. python build_medicalgraph.py把数据写入neo4j数据库
4. python chatbot_graph.py可以运行命令行版本的
5. streamlit run streamlit_app.py可以运行网页版的