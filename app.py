from flask import Flask
from routes import routes

app = Flask(__name__)
app.config['SECRET_KEY'] = '!#!@#!'

app.register_blueprint(routes)

if __name__ == '__main__':
    app.run(debug=True)
