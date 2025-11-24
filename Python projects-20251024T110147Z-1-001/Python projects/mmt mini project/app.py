from flask import Flask, render_template, request
from scrapping import scrape_mmt_hotels   # ✅ ye line add kar


app = Flask(__name__)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/scrape', methods=['POST'])
def scrape():
    url = request.form['url']
    hotels = scrape_mmt_hotels(url)
    return render_template('result.html', hotels=hotels, url=url)

if __name__ == '__main__':
    app.run(debug=True)
