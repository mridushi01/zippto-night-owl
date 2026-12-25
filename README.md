# Zippto Night Owl
- Report: [report.pdf](report.pdf)
- Live dashboard: https://zippto-night-owl-sagmqk7eczwgqwqwilg5fr.streamlit.app/
- SQL: [analysis.sql](analysis.sql), answers in `results/`

## Reproduce
Put the dataset files in `data/`, then:

    pip install duckdb pandas reportlab streamlit
    python run.py
    python make_report.py
    streamlit run app.py
