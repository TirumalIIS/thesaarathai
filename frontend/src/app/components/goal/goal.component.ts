import { CommonModule } from '@angular/common';
import { Component, OnInit } from '@angular/core';
import { AuthService } from '../../services/auth.service';
import { RegisterService } from '../../services/register.service';

@Component({
  selector: 'app-goal',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './goal.component.html',
  styleUrl: './goal.component.css'
})
export class GoalComponent implements OnInit {
//   getTagClass(tag: string) {
//   switch (tag) {
//     case 'exercise': return 'bg-warning text-dark';
//     case 'meal': return 'bg-success bg-opacity-10 text-success';
//     case 'work': return 'bg-primary bg-opacity-10 text-primary';
//     case 'study': return 'bg-purple bg-opacity-10 text-primary';
//     case 'break': return 'bg-info bg-opacity-10 text-info';
//     case 'personal': return 'bg-secondary bg-opacity-10 text-secondary';
//     case 'leisure': return 'bg-teal bg-opacity-10 text-success';
//     default: return 'bg-light text-muted';
//   }
// }

//  schedule = [
//     {
//       time: "09:00-09:30", title: "Morning Exercise: Badminton", subtitle: "Boost energy and focus for the day", tag: "exercise"
//     },
//     {
//       time: "09:30-10:00", title: "Breakfast", subtitle: "Nourish your body for a productive day", tag: "meal"
//     },
//     {
//       time: "10:00-12:00", title: "Work: Software Development Tasks", subtitle: "Progress in your current projects at work", tag: "work"
//     },
//     {
//       time: "12:00-13:00", title: "Lunch Break + Watch a Telugu Movie Clip", subtitle: "Relax and recharge", tag: "meal"
//     },
//     {
//       time: "13:00-15:00", title: "Study Session: Focus on GATE DA Concepts", subtitle: "Build knowledge towards cracking the GATE exam", tag: "study"
//     },
//     {
//       time: "15:00-15:15", title: "Short Break: Quick Walk or Stretch", subtitle: "Refresh your mind", tag: "break"
//     },
//     {
//       time: "15:15-17:00", title: "Work: Continue with Software Tasks", subtitle: "Maintain momentum in work achievements", tag: "work"
//     },
//     {
//       time: "17:00-18:00", title: "Financial Management: Review Budget & Goals", subtitle: "Enhance financial skills & plan for the future", tag: "personal"
//     },
//     {
//       time: "18:00-19:00", title: "Cricket Practice or Watch a Match Highlight", subtitle: "Enjoy your hobby and unwind", tag: "leisure"
//     },
//     {
//       time: "19:00-20:00", title: "Dinner", subtitle: "Healthy meal to wrap up the day", tag: "meal"
//     },
//     {
//       time: "20:00-21:00", title: "Leisure: Explore New AI Articles or Podcasts", subtitle: "Stay updated on technology and AI", tag: "leisure"
//     },
//     {
//       time: "21:00-22:00", title: "Relaxation: Meditation or Light Reading", subtitle: "Wind down and prepare for a restful night", tag: "leisure"
//     }
//   ];

//   recommendations = [
//     {
//       icon: 'bi bi-journal-code', 
//       title: 'Focus on Fundamentals', 
//       desc: 'Review key GATE concepts regularly to reinforce your understanding.'
//     },
//     {
//       icon: 'bi bi-cash-coin', 
//       title: 'Financial Management', 
//       desc: 'Consider using a budgeting app to track your expenses easily.'
//     },
//     {
//       icon: 'bi bi-lightbulb', 
//       title: 'Stay Informed', 
//       desc: 'Subscribe to a newsletter on AI developments for regular insights.'
//     }
//   ];

constructor(private goalService:RegisterService, private authService: AuthService){

}
recommendations:any
data:any;
isLoading = true;
errorMessage: string | null = null;
ngOnInit(): void {
  this.authService.loadSession();
  const uid = this.authService.getUid();
  if (!uid) {
    this.errorMessage = 'Sign in to see your personal goals.';
    this.isLoading = false;
    return;
  }

  this.goalService.fetchGoalData(uid).subscribe({
    next: res => {
      // API returns the useful payload as a JSON string in `recommendations`
      if (res?.recommendations && typeof res.recommendations === 'string') {
        try {
          this.data = JSON.parse(res.recommendations);
        } catch (e) {
          console.error('Failed to parse recommendations JSON', e);
          this.data = res.recommendations;
        }
      } else {
        this.data = res;
      }
      this.isLoading = false;
    },
    error: err => {
      console.error('Failed to load goal data', err);
      this.errorMessage = 'Unable to load your personal goal right now.';
      this.isLoading = false;
    }
  });
}

navigate(link: string): void {
  window.open(link, '_blank');
}

}
