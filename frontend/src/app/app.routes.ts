import { Routes } from '@angular/router';
import { HomeComponent } from './components/home/home.component';
import { ChatComponent } from './components/chat/chat.component';
import { GoalComponent } from './components/goal/goal.component';
import { RegisterComponent } from './components/register/register.component';
import { LoginComponent } from './components/login/login.component';
import { UserdetailsComponent } from './components/userdetails/userdetails.component';
import { NewsfeedComponent } from './components/newsfeed/newsfeed.component';
import { SummarizedComponent } from './components/summarized/summarized.component';
import { ProfileComponent } from './components/profile/profile.component';

export const routes: Routes = [

{ path: '', component: HomeComponent },      // Default landing page
  { path: 'chat', component: ChatComponent },
   { path: 'goal', component: GoalComponent } ,
   {path:'register',component:RegisterComponent} ,
   {path:'login',component:LoginComponent},
   {path:'userdetails',component:UserdetailsComponent}, 
   {path:'newsfeed',component:NewsfeedComponent},
   {path:'summarization',component:SummarizedComponent},
   {path:'profile',component:ProfileComponent}

];
