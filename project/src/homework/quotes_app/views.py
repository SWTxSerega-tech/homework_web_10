import requests
from bs4 import BeautifulSoup
from bson import ObjectId
from pymongo import MongoClient
from django.conf import settings
from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from .forms import RegisterForm, AuthorMongoForm, QuoteMongoForm

mongo_client = MongoClient(settings.MONGO_URI)
db = mongo_client[settings.MONGO_DB_NAME]
authors_col = db["authors"]
quotes_col = db["quotes"]

def main_view(request):
    tag_filter = request.GET.get('tag')
    query = {}
    if tag_filter:
        query['tags'] = tag_filter

    all_quotes = list(quotes_col.find(query))
    
    for q in all_quotes:
        q['id_str'] = str(q['_id'])
        if isinstance(q.get('author'), ObjectId):
            author_doc = authors_col.find_one({"_id": q['author']})
            q['author_name'] = author_doc['fullname'] if author_doc else "Unknown"
            q['author_id_str'] = str(q['author']) if author_doc else "#"
        else:
            q['author_name'] = q.get('author', 'Unknown')
            q['author_id_str'] = "#"

    pipeline = [
        {"$unwind": "$tags"},
        {"$group": {"_id": "$tags", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    top_tags = list(quotes_col.aggregate(pipeline))

    per_page = 10
    try:
        page = int(request.GET.get('page', 1))
    except ValueError:
        page = 1

    total_quotes = len(all_quotes)
    total_pages = (total_quotes + per_page - 1) // per_page if total_quotes > 0 else 1
    page = max(1, min(page, total_pages))

    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_quotes = all_quotes[start_idx:end_idx]

    return render(request, 'quotes_app/main.html', {
        'quotes': paginated_quotes,
        'top_tags': top_tags,
        'selected_tag': tag_filter,
        'page': page,
        'has_previous': page > 1,
        'has_next': page < total_pages,
        'previous_page_number': page - 1,
        'next_page_number': page + 1,
        'total_pages': total_pages
    })

def author_detail(request, author_id):
    author = authors_col.find_one({"_id": ObjectId(author_id)})
    return render(request, 'quotes_app/author.html', {'author': author})

def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            login(request, user)
            return redirect('/')
    else:
        form = RegisterForm()
    return render(request, 'quotes_app/register.html', {'form': form})

@login_required
def add_author(request):
    if request.method == 'POST':
        form = AuthorMongoForm(request.POST)
        if form.is_valid():
            authors_col.insert_one({
                "fullname": form.cleaned_data['fullname'],
                "born_date": form.cleaned_data['born_date'],
                "born_location": form.cleaned_data['born_location'],
                "description": form.cleaned_data['description']
            })
            return redirect('/')
    else:
        form = AuthorMongoForm()
    return render(request, 'quotes_app/add_author.html', {'form': form})

@login_required
def add_quote(request):
    all_authors = list(authors_col.find())
    if request.method == 'POST':
        form = QuoteMongoForm(request.POST, authors=all_authors)
        if form.is_valid():
            tags_str = form.cleaned_data.get('tags_input', '')
            tags_list = [t.strip() for t in tags_str.split(',') if t.strip()]
            
            quotes_col.insert_one({
                "quote": form.cleaned_data['quote'],
                "author": ObjectId(form.cleaned_data['author_id']),
                "tags": tags_list,
                "user_id": request.user.id
            })
            return redirect('/')
    else:
        form = QuoteMongoForm(authors=all_authors)
    return render(request, 'quotes_app/add_quote.html', {'form': form})

@login_required
def scrape_quotes(request):
    if request.method == 'POST':
        url = "http://quotes.toscrape.com"
        response = requests.get(url)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            quote_elements = soup.find_all('div', class_='quote')

            for elem in quote_elements:
                text = elem.find('span', class_='text').text
                author_name = elem.find('small', class_='author').text
                author_url = url + elem.find('a')['href']

                author_doc = authors_col.find_one({"fullname": author_name})
                if not author_doc:
                    auth_resp = requests.get(author_url)
                    born_date, born_location, description = "", "", ""
                    if auth_resp.status_code == 200:
                        auth_soup = BeautifulSoup(auth_resp.text, 'html.parser')
                        born_date = auth_soup.find('span', class_='author-born-date').text
                        born_location = auth_soup.find('span', class_='author-born-location').text
                        description = auth_soup.find('div', class_='author-description').text.strip()
                    
                    res = authors_col.insert_one({
                        "fullname": author_name,
                        "born_date": born_date,
                        "born_location": born_location,
                        "description": description
                    })
                    author_id = res.inserted_id
                else:
                    author_id = author_doc['_id']

                tags_meta = elem.find_all('a', class_='tag')
                tags_list = [t_meta.text for t_meta in tags_meta]

                exists_quote = quotes_col.find_one({"quote": text})
                if not exists_quote:
                    quotes_col.insert_one({
                        "quote": text,
                        "author": author_id,
                        "tags": tags_list
                    })
                        
        return redirect('/')
    return render(request, 'quotes_app/scrape.html')