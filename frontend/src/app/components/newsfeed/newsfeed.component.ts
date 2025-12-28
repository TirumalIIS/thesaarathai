import { CommonModule } from '@angular/common';
import { Component } from '@angular/core';
import { RegisterService } from '../../services/register.service';

interface NewsArticle {
  id: number;
  title: string;
  summary: string;
  category: string;
  source: string;
  timeAgo: string;
  colorClass: string;
  url: string;
}
@Component({
  selector: 'app-newsfeed',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './newsfeed.component.html',
  styleUrl: './newsfeed.component.css'
})
export class NewsfeedComponent {


//   categories: string[] = [
//     'All', 'Technology', 'AI', 'Business', 'Science',
//     'Health', 'Sports', 'Entertainment', 'Reading', 'Hiking'
//   ];

//   activeCategory = 'All';
//   articles: NewsArticle[] = [];
//   loading = true;

//   constructor(private newsService: RegisterService) {}

//   ngOnInit() {
//       const uid = localStorage.getItem("uid");  // 🔥 dynamic UID
//       this.loadNews(uid!);
//     // this.loadNews();
//   }

// loadNews(uid: string) {
//   this.newsService.NewsFeedData(uid).subscribe({
//     next: (res) => {
//       const raw = res.news_recommendations.top_news;
//       this.articles = raw.map((item: any, index: number) => ({
//         id: index + 1,
//         title: item.summary.substring(0, 60) + "…",
//         summary: item.summary,
//         category: item.category,
//         source: new URL(item.url).host,
//         timeAgo: this.getTimeAgo(item.date),
//         colorClass: this.getColor(item.category),
//         url: item.url
//       }));
//       this.loading = false;
//     },
//     error: () => (this.loading = false)
//   });
// }
 

//   get filteredArticles(): NewsArticle[] {
//     if (this.activeCategory === 'All') return this.articles;
//     return this.articles.filter(a => a.category === this.activeCategory);
//   }

//   setCategory(cat: string) {
//     this.activeCategory = cat;
//   }

//   /** Convert RFC date → '2 hours ago' */
//   getTimeAgo(dateStr: string): string {
//     const date = new Date(dateStr);
//     const diff = (Date.now() - date.getTime()) / 1000;
//     const hours = Math.floor(diff / 3600);
//     if (hours < 1) return "Just now";
//     if (hours < 24) return `${hours} hours ago`;
//     return `${Math.floor(hours / 24)} days ago`;
//   }

//   /** Assign color class based on category */
//   getColor(category: string): string {
//     switch (category.toLowerCase()) {
//       case 'technology': return 'bg-tech';
//       case 'business': return 'bg-business';
//       case 'science': return 'bg-science';
//       case 'ai': return 'bg-ai';
//       case 'reading': return 'bg-reading';
//       case 'hiking': return 'bg-hiking';
//       default: return 'bg-default';
//     }
//   }


  categories: string[] = ['All'];     // 🔥 Dynamic categories
  activeCategory = 'All';

  allArticles: NewsArticle[] = [];    // Full API list
  articles: NewsArticle[] = [];       // Filtered articles
  loading = true;

  constructor(private newsService: RegisterService) {}

  ngOnInit() {
    const uid = localStorage.getItem("uid");  // 🔥 dynamic UID
      this.loadNews(uid!);
  }

  loadNews(uid: string) {
    console.log("news endpoint hit")
    this.newsService.NewsFeedData(uid).subscribe({
      next: (res) => {
        console.log("not hit the news")
        const raw = res.news_recommendations.top_news;
        console.log("ppppppppppp")

        // 🔥 Map API response to articles
        this.allArticles = raw.map((item: any, index: number) => ({
          id: index + 1,
          title: item.summary.substring(0, 60) + '…',
          summary: item.summary,
          category: item.category,
          source: new URL(item.url).host,
          timeAgo: this.getTimeAgo(item.date),
          colorClass: this.getColor(item.category),
          url: item.url
        }));

        this.articles = this.allArticles;

        // 🔥 Extract Dynamic Categories
        // const uniqueCats: string[] = [
        //   ...new Set(raw.map((item: any) => item.category as string))
        // ];
        const uniqueCats: string[] = Array.from(
          new Set(raw.map((item: any) => String(item.category)))
        );


        this.categories = ['All', ...uniqueCats]; // Now dynamic

        this.loading = false;
      },
      error: () => (this.loading = false)
    });
  }

  // 🔥 Filter articles based on category
  setCategory(cat: string) {
    this.activeCategory = cat;

    if (cat === 'All') {
      this.articles = this.allArticles;
    } else {
      this.articles = this.allArticles.filter(a => a.category === cat);
    }
  }

  // Convert Date → "x hours ago"
  getTimeAgo(dateStr: string): string {
    const date = new Date(dateStr);
    const diff = (Date.now() - date.getTime()) / 1000;
    const hours = Math.floor(diff / 3600);

    if (hours < 1) return "Just now";
    if (hours < 24) return `${hours} hours ago`;
    return `${Math.floor(hours / 24)} days ago`;
  }

  // Assign colors to categories (optional)
  getColor(category: string): string {
    const key = category.toLowerCase();

    if (key.includes("sleep")) return 'bg-sleeping';
    if (key.includes("reading")) return 'bg-reading';
    if (key.includes("ips")) return 'bg-ips';
    if (key.includes("ias")) return 'bg-ias';

    return 'bg-default';
  }

}

  // categories: string[] = ['All', 'Technology', 'Business', 'Science', 'Health', 'Sports', 'Entertainment'];

  // activeCategory = 'All';

  // articles: NewsArticle[] = [
  //   {
  //     id: 1,
  //     title: 'AI Breakthrough: New Language Model Achieves Human-Level…',
  //     summary: 'Researchers have developed a groundbreaking AI system that demonstrates unprecedented natural…',
  //     category: 'Technology',
  //     source: 'techcrunch.com',
  //     timeAgo: '2 hours ago',
  //     colorClass: 'bg-tech'
  //   },
  //   {
  //     id: 2,
  //     title: 'Global Markets Rally as Economic Indicators Show Strong Growth',
  //     summary: 'Stock markets worldwide experienced significant gains today following positive economic data releases…',
  //     category: 'Business',
  //     source: 'bloomberg.com',
  //     timeAgo: '4 hours ago',
  //     colorClass: 'bg-business'
  //   },
  //   {
  //     id: 3,
  //     title: 'Scientists Discover Potential Treatment for Rare Genetic Disease',
  //     summary: 'A team of international researchers has identified a promising new therapeutic approach…',
  //     category: 'Science',
  //     source: 'nature.com',
  //     timeAgo: '6 hours ago',
  //     colorClass: 'bg-science'
  //   }
  // ];

  // get filteredArticles(): NewsArticle[] {
  //   if (this.activeCategory === 'All') {
  //     return this.articles;
  //   }
  //   return this.articles.filter(a => a.category === this.activeCategory);
  // }

  // setCategory(cat: string) {
  //   this.activeCategory = cat;
  // }