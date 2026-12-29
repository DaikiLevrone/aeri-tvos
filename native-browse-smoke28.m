#import <UIKit/UIKit.h>
#import "native-browse28.m"
#include <stdlib.h>
static void verify(BOOL condition,NSString *msg){if(!condition){NSLog(@"NATIVE_BROWSE_FAIL %@",msg);exit(1);}}
@interface SmokeScene : UIResponder<UIWindowSceneDelegate>
@property(nonatomic,strong) UIWindow *window;
@end
@implementation SmokeScene
-(void)scene:(UIScene *)scene willConnectToSession:(UISceneSession *)session options:(UISceneConnectionOptions *)options{
 if(![scene isKindOfClass:UIWindowScene.class])return;
 self.window=[[UIWindow alloc] initWithWindowScene:(UIWindowScene *)scene];self.window.rootViewController=[UIViewController new];[self.window makeKeyAndVisible];
 dispatch_after(dispatch_time(DISPATCH_TIME_NOW,2*NSEC_PER_SEC),dispatch_get_main_queue(),^{
  NSDictionary *tile=@{@"title":@"Test item",@"subtitle":@"Synthetic metadata",@"art":@"",@"action":@3,@"round":@NO};
  NSDictionary *snap=@{@"page":@"Search(test)",@"title":@"Test",@"section":@"Buscar",@"status":@"Synthetic only",@"sections":@[@{@"title":@"Test section",@"mode":@"rail",@"items":@[tile]}],
    @"sidebar":@[@{@"title":@"Test category",@"icon":@"star",@"selected":@YES,@"action":@5}],@"menu":@0,@"search":@1,@"account":@2,@"legacy":@4,@"refresh":@6,@"playing":@7,@"search_mode":@YES,@"query":@"test"};
  NSData *json=[NSJSONSerialization dataWithJSONObject:snap options:0 error:nil];NSString *text=[[NSString alloc] initWithData:json encoding:NSUTF8StringEncoding];
  daiki_browse_sync(text.UTF8String,17);
  DaikiBrowseController *c=daikiBrowseController;
  verify(c && daiki_browse_visible()==1 && c.parentViewController==self.window.rootViewController,@"actual native view attached");
  [c.view setNeedsLayout];[c.view layoutIfNeeded];[c.collection layoutIfNeeded];
  verify([c numberOfSectionsInCollectionView:c.collection]==1,@"section count");
  verify([c collectionView:c.collection numberOfItemsInSection:0]==1,@"item count");
  verify([c preferredFocusEnvironments].firstObject==c.collection,@"collection is preferred focus environment");
  NSIndexPath *ip=[NSIndexPath indexPathForItem:0 inSection:0];
  DaikiBrowseCell *cell=(DaikiBrowseCell *)[c.collection cellForItemAtIndexPath:ip];
  verify(cell && [cell canBecomeFocused] && [cell.titleText.text isEqualToString:@"Test item"],@"real visible native focusable item");
  uint64_t rev=0;int action=-1;
  [c.headerButton sendActionsForControlEvents:UIControlEventPrimaryActionTriggered];
  verify(daiki_browse_take(&rev,&action)&&rev==17&&action==0,@"native menu fires backend request");
  [c.searchButton sendActionsForControlEvents:UIControlEventPrimaryActionTriggered];
  verify(daiki_browse_take(&rev,&action)&&rev==17&&action==1,@"native search fires backend request");
  [c collectionView:c.collection didSelectItemAtIndexPath:ip];
  verify(daiki_browse_take(&rev,&action)&&rev==17&&action==3,@"collection selection fires original action index");
  UIButton *category=(UIButton *)c.sidebar.arrangedSubviews.firstObject;
  [category sendActionsForControlEvents:UIControlEventPrimaryActionTriggered];
  verify(daiki_browse_take(&rev,&action)&&rev==17&&action==5,@"library category route");
  NSDictionary *linkTile=@{@"title":@"Vincular iPhone",@"subtitle":@"Código de seis dígitos",@"art":@"",@"action":@9,@"round":@NO};
  NSDictionary *link=@{@"page":@"LinkSettings",@"title":@"Control desde iPhone",@"section":@"Control desde iPhone",@"status":@"Activo en tu red local",@"sections":@[@{@"title":@"Conexiones",@"mode":@"list",@"items":@[linkTile]}],@"sidebar":@[],@"menu":@8,@"legacy":@8,@"search_mode":@NO};
  NSData *lj=[NSJSONSerialization dataWithJSONObject:link options:0 error:nil];NSString *lt=[[NSString alloc] initWithData:lj encoding:NSUTF8StringEncoding];daiki_browse_sync(lt.UTF8String,18);
  [c.view layoutIfNeeded];[c.collection layoutIfNeeded];
  verify(c.legacyButton.hidden&&c.searchButton.hidden&&c.accountButton.hidden&&c.playingButton.hidden,@"no extra menu choices on Link settings");
  verify([c.titleLabel.text isEqualToString:@"Control desde iPhone"],@"native link title");
  [c collectionView:c.collection didSelectItemAtIndexPath:ip];verify(daiki_browse_take(&rev,&action)&&rev==18&&action==9,@"pair route reaches native action");
  [c.headerButton sendActionsForControlEvents:UIControlEventPrimaryActionTriggered];verify(daiki_browse_take(&rev,&action)&&rev==18&&action==8,@"back closes native pairing route");
  daiki_browse_hide();verify(daiki_browse_visible()==0&&c.view.hidden,@"now playing fallback releases native focus ownership");
  if(@available(tvOS 26.0,*)){verify(browseUsesNativeGlass(),@"native Glass configuration on tvOS 26");}
  NSLog(@"NATIVE_BROWSE_SMOKE_PASS attached focusable cell menu search selection category hide; glass=%d",browseUsesNativeGlass());
  exit(0);
 });
}
@end
@interface SmokeApp : UIResponder<UIApplicationDelegate>
@end
@implementation SmokeApp
-(UISceneConfiguration *)application:(UIApplication *)app configurationForConnectingSceneSession:(UISceneSession *)session options:(UISceneConnectionOptions *)options{
 UISceneConfiguration *cfg=[[UISceneConfiguration alloc] initWithName:@"Smoke" sessionRole:session.role];cfg.delegateClass=SmokeScene.class;return cfg;
}
@end
int main(int argc,char **argv){@autoreleasepool{return UIApplicationMain(argc,argv,nil,NSStringFromClass(SmokeApp.class));}}
