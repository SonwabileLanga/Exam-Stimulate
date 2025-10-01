# South African Exam Simulator

A comprehensive web application for South African students to practice with authentic past examination papers from the Department of Basic Education.

## 🎯 Features

- **172+ Question Papers** from 2009-2024
- **817 PDF Files** available for download
- **32 Subjects** covering all South African curriculum areas
- **Real-time Exam Simulation** with timed practice tests
- **Study Mode** for focused learning
- **Advanced Search & Filtering** by subject, year, exam type
- **Mobile-Responsive Design** works on all devices
- **Background Scraping** automatically finds new papers
- **User Authentication** with student/teacher roles

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Django 4.2+
- Virtual Environment

### Installation

1. **Clone the repository:**
```bash
git clone https://github.com/SonwabileLanga/Exam-Stimulate.git
cd Exam-Stimulate
```

2. **Create virtual environment:**
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Run migrations:**
```bash
python manage.py makemigrations
python manage.py migrate
```

5. **Create superuser:**
```bash
python manage.py createsuperuser
```

6. **Generate sample data:**
```bash
python manage.py generate_sample_papers --count 100
```

7. **Start the server:**
```bash
python manage.py runserver
```

8. **Access the application:**
- Local: http://localhost:8000
- Network: http://0.0.0.0:8000

## 📚 Available Subjects

- **Languages:** English, Afrikaans, IsiZulu, IsiXhosa, Sesotho, Setswana, Sepedi, Siswati, Tshivenda, Xitsonga, IsiNdebele
- **Sciences:** Mathematics, Physical Sciences, Life Sciences, Agricultural Sciences
- **Humanities:** History, Geography, Economics, Business Studies, Accounting
- **Technology:** Computer Applications Technology, Information Technology
- **Arts:** Dramatic Arts, Music, Visual Arts, Engineering Graphics
- **Other:** Consumer Studies, Hospitality Studies, Tourism, Religion Studies, Philosophy

## 🎓 How to Use

### For Students:
1. **Register** for a student account
2. **Browse Question Papers** using search and filters
3. **Start an Exam** to take timed practice tests
4. **Use Study Mode** for focused learning
5. **Download PDFs** for offline study

### For Teachers:
1. **Register** for a teacher account
2. **Access Admin Panel** to manage content
3. **Monitor Student Progress** through the dashboard
4. **Upload Additional Papers** as needed

## 🔧 Admin Features

- **Paper Management:** Add, edit, approve examination papers
- **User Management:** Manage student and teacher accounts
- **Scraping Control:** Monitor background paper collection
- **Analytics:** View usage statistics and progress

## 📱 Mobile Access

The application is fully responsive and works on:
- 📱 Mobile phones
- 📱 Tablets
- 💻 Laptops
- 🖥️ Desktop computers

## 🌐 Background Scraping

The system automatically scrapes new examination papers from:
- education.gov.za (Department of Basic Education)
- Additional South African education sources

## 📊 Database Content

- **Total Papers:** 172+ examination papers
- **PDF Files:** 817 downloadable files
- **Subjects:** 32 curriculum subjects
- **Years Covered:** 2009-2024
- **Languages:** All 11 official South African languages

## 🛠️ Technical Stack

- **Backend:** Django 4.2, Python 3.8+
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5
- **Database:** SQLite (development), PostgreSQL (production ready)
- **Scraping:** BeautifulSoup4, Requests
- **API:** Django REST Framework
- **Authentication:** Django built-in auth system

## 📁 Project Structure

```
Exam-Stimulate/
├── exams/                 # Main Django app
│   ├── models.py         # Database models
│   ├── views.py          # API views
│   ├── views_frontend.py # Frontend views
│   ├── urls.py           # URL routing
│   └── templates/        # HTML templates
├── scraper/              # Web scraping module
│   ├── scrapers.py       # Main scrapers
│   ├── models.py         # Scraping models
│   └── management/       # Django commands
├── templates/            # Base templates
├── static/              # Static files
├── media/               # User uploads
└── requirements.txt     # Python dependencies
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

This project is open source and available under the MIT License.

## 📞 Contact

- **Developer:** Sonwabile Langa
- **Email:** langasonwabile1993@gmail.com
- **GitHub:** [@SonwabileLanga](https://github.com/SonwabileLanga)

## 🙏 Acknowledgments

- South African Department of Basic Education for examination papers
- Django community for the excellent framework
- All contributors and testers

---

**🎓 Empowering South African students with authentic past papers for better exam preparation!**