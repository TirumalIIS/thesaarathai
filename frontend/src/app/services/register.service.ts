import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs'; 
import { HttpErrorResponse } from '@angular/common/http';
import { throwError } from 'rxjs';
import { catchError } from 'rxjs/operators';
interface ChatApiResponse {
  chat_id: string;
  answer: string;
}
@Injectable({
  providedIn: 'root'
})
export class RegisterService {

 private apiUrl = 'https://thesaarathiaiapi.integeritsolutions.com/api/register/';
 private profileEditUrl = 'https://thesaarathiaiapi.integeritsolutions.com/api/profile/edit/';

  constructor(private http: HttpClient) {}

  registerUser(userData: any): Observable<any> {
    return this.http.post(this.apiUrl, userData);
  }


  private apiUrls = 'https://thesaarathiaiapi.integeritsolutions.com/api/login/';


  loginUser(credentials: any): Observable<any> {
    return this.http.post(this.apiUrls, credentials);
  }

  // Goal

private baseUrl = 'https://thesaarathiaiapi.integeritsolutions.com/api/chat/';
fetchGoalData(uid: string): Observable<any> {
  const params = { uid };
  return this.http.get<any>(this.baseUrl, { params });
}

 private apiUrlsss = 'https://thesaarathiaiapi.integeritsolutions.com/api/profile/';
  submitUserDetails(data: any): Observable<any> {
    return this.http.post(this.apiUrlsss, data);
  }

  getProfile(uid: string): Observable<any> {
    const params = { uid };
    return this.http.get<any>(this.apiUrlsss, { params });
  }

  editProfile(uid: string, updates: any): Observable<any> {
    const params = { uid };
    const payload = { uid, ...(updates ?? {}) };
    return this.http.post<any>(this.profileEditUrl, payload, { params });
  }

  // news Feed 
private newsurl = 'https://thesaarathiaiapi.integeritsolutions.com/api/news/';
NewsFeedData(uid: string): Observable<any> {
  const params = { uid };
  return this.http.get<any>(this.newsurl, { params });
}
  private readonly endpoint = 'https://thesaarathiaiapi.integeritsolutions.com/api/summarize/';


  summarize(formData: FormData): Observable<any> {
    return this.http.post<any>(this.endpoint, formData).pipe(
      catchError((error: HttpErrorResponse) => {
        const detail =
          error.error?.detail ||
          error.error?.message ||
          error.message ||
          'Something went wrong while summarizing.';
        return throwError(() => detail);
      })
    );
  }




private chaturl = 'https://thesaarathiaiapi.integeritsolutions.com/api/chatpost/';

chatWithSaarathi(user_id: string, question: string): Observable<ChatApiResponse> {
  const body = { user_id, question };
  return this.http.post<ChatApiResponse>(this.chaturl, body);
}
private chathistory = 'https://thesaarathiaiapi.integeritsolutions.com/api/chat/history/';


getChatHistory(user_id: string): Observable<any[]> {
  const params = { user_id };
  return this.http.get<any[]>(this.chathistory, { params });
}


}
