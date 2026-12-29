
// Daiki Music V27 UIKit catalogue. Original independent implementation;
// Apple Music user-recorded screenshots used as layout reference, no third-party source copied.
#import <Foundation/Foundation.h>
#import <UIKit/UIKit.h>
#import <stdatomic.h>
#import <stdint.h>
#import <QuartzCore/QuartzCore.h>
static atomic_int daikiBrowseVisible;
static NSMutableArray<NSArray<NSNumber *> *> *daikiBrowseEvents;
static NSCache<NSString *,UIImage *> *daikiBrowseArt;
static NSURLSession *daikiBrowseArtSession;
static NSString *browseText(id x){return [x isKindOfClass:NSString.class]?x:@"";}
static NSArray *browseArray(id x){return [x isKindOfClass:NSArray.class]?x:@[];}
static void browseSend(uint64_t revision,NSInteger action){
 if(action<0 || action>INT32_MAX)return;
 @synchronized(UIViewController.class){
    if(!daikiBrowseEvents)daikiBrowseEvents=[NSMutableArray array];
    if(daikiBrowseEvents.count<32)[daikiBrowseEvents addObject:@[@(revision),@(action)]];
 }
}
int daiki_browse_take(uint64_t *revision,int *action){
 @synchronized(UIViewController.class){
   if(!daikiBrowseEvents.count)return 0;
   NSArray<NSNumber*> *event=daikiBrowseEvents.firstObject;
   [daikiBrowseEvents removeObjectAtIndex:0];*revision=event[0].unsignedLongLongValue;*action=event[1].intValue;return 1;
 }
}
int daiki_browse_visible(void){return atomic_load(&daikiBrowseVisible);}
static UIColor *browseInk(void){return [UIColor colorWithRed:.07 green:.10 blue:.14 alpha:1];}
static UIColor *browseDim(void){return [UIColor colorWithRed:.25 green:.29 blue:.35 alpha:1];}
// UIKit, not a painted approximation, supplies the native glass material on tvOS 26.
static BOOL browseUsesNativeGlass(void){
#if defined(__TV_OS_VERSION_MAX_ALLOWED) && __TV_OS_VERSION_MAX_ALLOWED >= 260000
 if(@available(tvOS 26.0,*))return YES;
#endif
 return NO;
}
static UIButtonConfiguration *browsePillConfiguration(BOOL glass){
#if defined(__TV_OS_VERSION_MAX_ALLOWED) && __TV_OS_VERSION_MAX_ALLOWED >= 260000
 if(@available(tvOS 26.0,*)){if(glass)return [UIButtonConfiguration glassButtonConfiguration];}
#endif
 if(glass){
   UIButtonConfiguration *cfg=[UIButtonConfiguration filledButtonConfiguration];
   cfg.baseBackgroundColor=[UIColor colorWithWhite:1 alpha:.53];return cfg;
 }
 return [UIButtonConfiguration plainButtonConfiguration];
}
static UILabel *browseLabel(CGFloat point,UIFontWeight weight,UIColor *color){
 UILabel *label=[UILabel new];label.font=[UIFont systemFontOfSize:point weight:weight];label.textColor=color;label.numberOfLines=1;label.lineBreakMode=NSLineBreakByTruncatingTail;return label;
}
static BOOL browseArtURL(NSURL *url){
 if (![url.scheme.lowercaseString isEqualToString:@"https"])return NO;
 NSString *host=url.host.lowercaseString;
 return [host isEqualToString:@"i.ytimg.com"]||[host isEqualToString:@"i9.ytimg.com"]||
 [host isEqualToString:@"googleusercontent.com"]||[host hasSuffix:@".googleusercontent.com"]||
 [host isEqualToString:@"ggpht.com"]||[host hasSuffix:@".ggpht.com"];
}
@interface DaikiBrowseCell : UICollectionViewCell
@property(nonatomic,strong) UIImageView *art;
@property(nonatomic,strong) UILabel *titleText;
@property(nonatomic,strong) UILabel *subtitle;
@property(nonatomic,strong) UIView *tile;
@property(nonatomic,copy) NSString *artKey;
@property(nonatomic,copy) NSString *mode;
@property(nonatomic,strong) NSURLSessionDataTask *artTask;
@property(nonatomic) BOOL roundArtwork;
-(void)fill:(NSDictionary *)item mode:(NSString *)mode;
@end
@implementation DaikiBrowseCell
-(instancetype)initWithFrame:(CGRect)frame{
 if((self=[super initWithFrame:frame])){
  _tile=[UIView new];_tile.layer.cornerRadius=18;_tile.layer.cornerCurve=kCACornerCurveContinuous;
  _art=[UIImageView new];_art.contentMode=UIViewContentModeScaleAspectFill;_art.clipsToBounds=YES;_art.layer.cornerCurve=kCACornerCurveContinuous;
  _art.backgroundColor=[UIColor colorWithWhite:.19 alpha:.15];_art.tintColor=[UIColor colorWithWhite:1 alpha:.8];
  _titleText=browseLabel(30,UIFontWeightSemibold,browseInk());_subtitle=browseLabel(23,UIFontWeightRegular,browseDim());
  [self.contentView addSubview:_tile];[_tile addSubview:_art];[_tile addSubview:_titleText];[_tile addSubview:_subtitle];
  self.clipsToBounds=NO;self.contentView.clipsToBounds=NO;self.isAccessibilityElement=YES;
 }
 return self;
}
-(BOOL)canBecomeFocused{return YES;}
-(void)prepareForReuse{
 [super prepareForReuse];[_artTask cancel];_artTask=nil;_artKey=nil;_art.image=nil;_tile.transform=CGAffineTransformIdentity;
}
-(void)fill:(NSDictionary *)item mode:(NSString *)mode{
 self.mode=mode;self.roundArtwork=[item[@"round"] boolValue];self.titleText.text=browseText(item[@"title"]);self.subtitle.text=browseText(item[@"subtitle"]);
 self.accessibilityLabel=self.subtitle.text.length?[NSString stringWithFormat:@"%@, %@",self.titleText.text,self.subtitle.text]:self.titleText.text;
 self.accessibilityTraits=UIAccessibilityTraitButton;
 BOOL row=[mode isEqualToString:@"list"];BOOL category=[mode isEqualToString:@"categories"];
 UIColor *categoryColor=[UIColor colorWithHue:((self.titleText.text.hash%16)/16.0) saturation:.69 brightness:.74 alpha:1];
 self.tile.backgroundColor=row?[UIColor colorWithWhite:1 alpha:.33]:category?categoryColor:UIColor.clearColor;
 self.titleText.textColor=category?UIColor.whiteColor:browseInk();self.subtitle.textColor=category?UIColor.whiteColor:browseDim();
 self.art.hidden=category;
 NSString *key=browseText(item[@"art"]);
 if(![_artKey isEqualToString:key]){
  [_artTask cancel];_artTask=nil;_artKey=key;
  self.art.image=[UIImage systemImageNamed:@"music.note"];
  self.art.contentMode=UIViewContentModeScaleAspectFit;
  if(!daikiBrowseArt){daikiBrowseArt=[NSCache new];daikiBrowseArt.countLimit=180;daikiBrowseArt.totalCostLimit=60*1024*1024;}
  UIImage *cached=[daikiBrowseArt objectForKey:key];
  if(cached){self.art.contentMode=UIViewContentModeScaleAspectFill;self.art.image=cached;}
  else if(key.length){
   NSURL *url=[NSURL URLWithString:key];
   if(browseArtURL(url)){
    if(!daikiBrowseArtSession){
      NSURLSessionConfiguration *c=NSURLSessionConfiguration.ephemeralSessionConfiguration;c.timeoutIntervalForRequest=12;c.HTTPMaximumConnectionsPerHost=4;c.URLCache=nil;
      daikiBrowseArtSession=[NSURLSession sessionWithConfiguration:c];
    }
    __weak typeof(self) weak=self;
    self.artTask=[daikiBrowseArtSession dataTaskWithURL:url completionHandler:^(NSData *data,NSURLResponse *response,NSError *error){
      if(error||!data.length||data.length>8*1024*1024||![response.MIMEType.lowercaseString hasPrefix:@"image/"]||!browseArtURL(response.URL))return;
      UIImage *img=[UIImage imageWithData:data];if(!img)return;
      [daikiBrowseArt setObject:img forKey:key cost:(NSUInteger)(img.size.width*img.size.height*4)];
      dispatch_async(dispatch_get_main_queue(),^{DaikiBrowseCell *cell=weak;if([cell.artKey isEqualToString:key]){cell.art.contentMode=UIViewContentModeScaleAspectFill;cell.art.image=img;}});
    }];[self.artTask resume];
   }
  }
 }
 [self setNeedsLayout];
}
-(void)layoutSubviews{
 [super layoutSubviews];CGRect r=self.contentView.bounds;CGFloat w=r.size.width,h=r.size.height;
 self.tile.frame=r;
 BOOL list=[self.mode isEqualToString:@"list"],category=[self.mode isEqualToString:@"categories"],hero=[self.mode isEqualToString:@"hero"];
 if(list){
  CGFloat side=MIN(82,h-14);self.art.frame=CGRectMake(10,(h-side)/2,side,side);self.art.layer.cornerRadius=10;
  self.titleText.frame=CGRectMake(side+26,13,w-side-45,38);self.subtitle.frame=CGRectMake(side+26,52,w-side-45,30);return;
 }
 if(category){self.titleText.frame=CGRectMake(22,h-76,w-44,58);self.titleText.numberOfLines=2;self.subtitle.frame=CGRectZero;return;}
 self.titleText.numberOfLines=1;
 CGFloat height=hero?MAX(60,h-90):MIN(w,MAX(40,h-80));
 self.art.frame=CGRectMake(0,0,w,height);self.art.layer.cornerRadius=self.roundArtwork?MIN(w,height)*.5:14;
 self.titleText.frame=CGRectMake(1,height+8,w-2,35);self.subtitle.frame=CGRectMake(1,height+44,w-2,28);
}
-(void)didUpdateFocusInContext:(UIFocusUpdateContext *)context withAnimationCoordinator:(UIFocusAnimationCoordinator *)coordinator{
 [super didUpdateFocusInContext:context withAnimationCoordinator:coordinator];
 [coordinator addCoordinatedAnimations:^{
   BOOL focused=self.isFocused;
   self.tile.transform=focused?CGAffineTransformMakeScale(1.045,1.045):CGAffineTransformIdentity;
   self.tile.layer.shadowColor=UIColor.blackColor.CGColor;self.tile.layer.shadowOpacity=focused?.28:0;
   self.tile.layer.shadowRadius=focused?16:0;self.tile.layer.shadowOffset=CGSizeMake(0,10);
   if([self.mode isEqualToString:@"list"])self.tile.backgroundColor=[UIColor colorWithWhite:1 alpha:focused?.96:.33];
   self.layer.zPosition=focused?4:0;
 } completion:nil];
}
@end
@interface DaikiBrowseHeading : UICollectionReusableView
@property(nonatomic,strong) UILabel *titleText;
@end
@implementation DaikiBrowseHeading
-(instancetype)initWithFrame:(CGRect)frame{
 if((self=[super initWithFrame:frame])){_titleText=browseLabel(39,UIFontWeightBold,browseInk());[self addSubview:_titleText];}
 return self;
}
-(void)layoutSubviews{[super layoutSubviews];self.titleText.frame=self.bounds;}
@end
@interface DaikiBrowseController : UIViewController<UICollectionViewDelegate,UICollectionViewDataSource>
@property(nonatomic,strong) NSDictionary *snapshot;
@property(nonatomic,strong) UICollectionView *collection;
@property(nonatomic,strong) UIButton *headerButton;
@property(nonatomic,strong) UIButton *searchButton;
@property(nonatomic,strong) UIButton *legacyButton;
@property(nonatomic,strong) UIButton *refreshButton;
@property(nonatomic,strong) UIButton *accountButton;
@property(nonatomic,strong) UIButton *playingButton;
@property(nonatomic,strong) UILabel *titleLabel;
@property(nonatomic,strong) UILabel *statusLabel;
@property(nonatomic,strong) UIStackView *sidebar;
@property(nonatomic,strong) CAGradientLayer *gradient;
@property(nonatomic) uint64_t revision;
@property(nonatomic) uint64_t requestedMore;
@property(nonatomic,strong) NSIndexPath *lastFocus;
-(void)applySnapshot:(NSDictionary *)snapshot revision:(uint64_t)revision;
@end
@implementation DaikiBrowseController
-(UIButton *)pill:(NSString *)name icon:(NSString *)icon action:(SEL)selector{
 UIButtonConfiguration *configuration=browsePillConfiguration(YES);
 configuration.title=name;configuration.image=[UIImage systemImageNamed:icon];configuration.imagePadding=12;
 configuration.cornerStyle=UIButtonConfigurationCornerStyleCapsule;configuration.baseForegroundColor=browseInk();

 configuration.contentInsets=NSDirectionalEdgeInsetsMake(14,23,14,23);
 UIButton *button=[UIButton buttonWithConfiguration:configuration primaryAction:nil];[button addTarget:self action:selector forControlEvents:UIControlEventPrimaryActionTriggered];return button;
}
-(NSArray *)sections{return browseArray(self.snapshot[@"sections"]);}
-(NSDictionary *)sectionAt:(NSInteger)index {NSArray *sections=[self sections];return index>=0&&index<sections.count?sections[index]:@{};}
-(void)viewDidLoad {
 [super viewDidLoad];
 self.view.backgroundColor=[UIColor colorWithRed:.82 green:.85 blue:.91 alpha:1];
 self.gradient=[CAGradientLayer layer];self.gradient.colors=@[(__bridge id)[UIColor colorWithRed:.85 green:.97 blue:.99 alpha:1].CGColor,
 (__bridge id)[UIColor colorWithRed:.68 green:.82 blue:.91 alpha:1].CGColor,(__bridge id)[UIColor colorWithRed:.78 green:.77 blue:.84 alpha:1].CGColor];
 self.gradient.locations=@[@0,@.44,@1];self.gradient.startPoint=CGPointMake(.55,0);self.gradient.endPoint=CGPointMake(.25,1);
 [self.view.layer insertSublayer:self.gradient atIndex:0];
 self.headerButton=[self pill:@"Daiki Music" icon:@"chevron.left" action:@selector(menuPressed)];
 self.searchButton=[self pill:@"Buscar" icon:@"magnifyingglass" action:@selector(searchPressed)];
 self.legacyButton=[self pill:@"" icon:@"ellipsis.circle" action:@selector(legacyPressed)];
 self.refreshButton=[self pill:@"Actualizar" icon:@"arrow.clockwise" action:@selector(refreshPressed)];
 self.accountButton=[self pill:@"Cuenta" icon:@"person.crop.circle" action:@selector(accountPressed)];
 self.playingButton=[self pill:@"En reproducción" icon:@"play.circle" action:@selector(playingPressed)];
 self.titleLabel=browseLabel(62,UIFontWeightBold,browseInk());self.statusLabel=browseLabel(26,UIFontWeightMedium,browseDim());
 self.sidebar=[[UIStackView alloc] initWithFrame:CGRectZero];self.sidebar.axis=UILayoutConstraintAxisVertical;self.sidebar.spacing=8;self.sidebar.alignment=UIStackViewAlignmentFill;
 [self.view addSubview:self.headerButton];[self.view addSubview:self.searchButton];[self.view addSubview:self.refreshButton];[self.view addSubview:self.accountButton];[self.view addSubview:self.legacyButton];[self.view addSubview:self.playingButton];
 [self.view addSubview:self.titleLabel];[self.view addSubview:self.statusLabel];[self.view addSubview:self.sidebar];
 __weak typeof(self) weak=self;
 UICollectionViewCompositionalLayout *layout=[[UICollectionViewCompositionalLayout alloc] initWithSectionProvider:^NSCollectionLayoutSection *(NSInteger section, id<NSCollectionLayoutEnvironment> env){
  NSDictionary *data=[weak sectionAt:section];NSString *mode=browseText(data[@"mode"]);CGFloat width=env.container.effectiveContentSize.width;
  BOOL list=[mode isEqualToString:@"list"],grid=[mode isEqualToString:@"grid"],cat=[mode isEqualToString:@"categories"],hero=[mode isEqualToString:@"hero"];
  NSInteger cols=(NSInteger)MAX(2,floor((width+24)/260));cols=MIN(cols,6);
  if(cat)cols=MIN(cols,4);
  CGFloat gap=24;CGFloat tile=list?width:hero?(width-gap)/2:((width-gap*(cols-1))/cols);
  CGFloat height=list?104:cat?tile*.56:hero?tile*.68+82:tile+82;
  NSCollectionLayoutDimension *itemW=(list||!grid&&!cat)?[NSCollectionLayoutDimension fractionalWidthDimension:1]:[NSCollectionLayoutDimension fractionalWidthDimension:1.0/(CGFloat)cols];
  NSCollectionLayoutSize *itemSize=[NSCollectionLayoutSize sizeWithWidthDimension:itemW heightDimension:[NSCollectionLayoutDimension fractionalHeightDimension:1]];
  NSCollectionLayoutItem *item=[NSCollectionLayoutItem itemWithLayoutSize:itemSize];item.contentInsets=NSDirectionalEdgeInsetsMake(6,6,6,6);
  NSCollectionLayoutDimension *groupW=(list||grid||cat)?[NSCollectionLayoutDimension fractionalWidthDimension:1]:[NSCollectionLayoutDimension absoluteDimension:tile+12];
  NSCollectionLayoutSize *groupSize=[NSCollectionLayoutSize sizeWithWidthDimension:groupW heightDimension:[NSCollectionLayoutDimension absoluteDimension:height+12]];
  NSCollectionLayoutGroup *group=(grid||cat)?[NSCollectionLayoutGroup horizontalGroupWithLayoutSize:groupSize repeatingSubitem:item count:cols]:[NSCollectionLayoutGroup horizontalGroupWithLayoutSize:groupSize subitems:@[item]];
  if(grid||cat)group.interItemSpacing=[NSCollectionLayoutSpacing fixedSpacing:12];
  NSCollectionLayoutSection *s=[NSCollectionLayoutSection sectionWithGroup:group];s.interGroupSpacing=12;s.contentInsets=NSDirectionalEdgeInsetsMake(12,0,35,0);
  if(!list&&!grid&&!cat)s.orthogonalScrollingBehavior=UICollectionLayoutSectionOrthogonalScrollingBehaviorContinuousGroupLeadingBoundary;
  if(browseText(data[@"title"]).length){
   NSCollectionLayoutSize *size=[NSCollectionLayoutSize sizeWithWidthDimension:[NSCollectionLayoutDimension fractionalWidthDimension:1] heightDimension:[NSCollectionLayoutDimension absoluteDimension:58]];
   NSCollectionLayoutBoundarySupplementaryItem *heading=[NSCollectionLayoutBoundarySupplementaryItem boundarySupplementaryItemWithLayoutSize:size elementKind:UICollectionElementKindSectionHeader alignment:NSRectAlignmentTop];
   s.boundarySupplementaryItems=@[heading];
  }
  return s;
 }];
 self.collection=[[UICollectionView alloc] initWithFrame:CGRectZero collectionViewLayout:layout];
 self.collection.backgroundColor=UIColor.clearColor;self.collection.clipsToBounds=YES;
 self.collection.delegate=self;self.collection.dataSource=self;self.collection.remembersLastFocusedIndexPath=YES;self.collection.showsVerticalScrollIndicator=NO;
 [self.collection registerClass:DaikiBrowseCell.class forCellWithReuseIdentifier:@"tile"];
 [self.collection registerClass:DaikiBrowseHeading.class forSupplementaryViewOfKind:UICollectionElementKindSectionHeader withReuseIdentifier:@"heading"];
 [self.view addSubview:self.collection];[self.view bringSubviewToFront:self.headerButton];
 UITapGestureRecognizer *menuTap=[[UITapGestureRecognizer alloc] initWithTarget:self action:@selector(menuPressed)];menuTap.allowedPressTypes=@[@(UIPressTypeMenu)];[self.view addGestureRecognizer:menuTap];
}
-(void)viewDidLayoutSubviews {
 [super viewDidLayoutSubviews];self.gradient.frame=self.view.bounds;
 CGFloat w=self.view.bounds.size.width,h=self.view.bounds.size.height;UIEdgeInsets safe=self.view.safeAreaInsets;
 CGFloat x=MAX(54,safe.left),right=MAX(54,safe.right),y=MAX(30,safe.top*.55);
 CGFloat width=w-x-right;
 CGFloat headerWidth=MIN(300,MAX(178,[self.headerButton sizeThatFits:CGSizeMake(320,66)].width));self.headerButton.frame=CGRectMake(x,y,headerWidth,66);
 self.searchButton.frame=CGRectMake(x+headerWidth+24,y,MIN(width*.35,610),66);
 CGFloat bw=MIN(198,width*.13);
 self.legacyButton.frame=CGRectMake(w-right-74,y,74,66);
 self.refreshButton.frame=CGRectMake(w-right-bw-90,y,bw,66);
 self.accountButton.frame=CGRectMake(w-right-bw-90-(self.refreshButton.hidden?0:bw+15),y,bw,66);
 BOOL hasTitle=![self.titleLabel.text isEqualToString:browseText(self.snapshot[@"section"])]||!self.sidebar.hidden;
 self.titleLabel.hidden=!hasTitle;
 CGRect title=CGRectMake(x,y+82,width,hasTitle?74:0);
 CGFloat side=self.sidebar.hidden?0:MIN(350,width*.22);
 self.sidebar.frame=CGRectMake(x,y+94,side?side-24:0,MIN(h-y-110,self.sidebar.arrangedSubviews.count*64));
 title.origin.x+=side;title.size.width-=side;
 self.titleLabel.frame=title;
 CGFloat statusHeight=self.statusLabel.text.length?42:0;
 self.statusLabel.frame=CGRectMake(title.origin.x,CGRectGetMaxY(title)+3,title.size.width,statusHeight);
 CGFloat top=CGRectGetMaxY(title)+statusHeight+12;
 CGFloat bottom=self.playingButton.hidden?MAX(42,safe.bottom):MAX(110,safe.bottom);
 self.collection.frame=CGRectMake(x+side,top,width-side,MAX(100,h-top-bottom));
 self.playingButton.frame=CGRectMake(x,h-bottom+8,MIN(760,width),66);
}
-(NSArray<id<UIFocusEnvironment>> *)preferredFocusEnvironments {
 if([self sections].count)return @[self.collection,self.headerButton];
 return self.searchButton.hidden?@[self.headerButton]:@[self.searchButton,self.headerButton];
}
-(void)sendKey:(NSString *)key {
 id value=self.snapshot[key];if([value isKindOfClass:NSNumber.class])browseSend(self.revision,[value integerValue]);
}
-(void)menuPressed{[self sendKey:@"menu"];}
-(void)searchPressed{[self sendKey:@"search"];}
-(void)legacyPressed{[self sendKey:@"legacy"];}
-(void)refreshPressed{[self sendKey:@"refresh"];}
-(void)accountPressed{[self sendKey:@"account"];}
-(void)playingPressed{[self sendKey:@"playing"];}
-(void)categoryPressed:(UIButton *)button{browseSend(self.revision,button.tag);}
-(void)applySnapshot:(NSDictionary *)snapshot revision:(uint64_t)revision{
 NSDictionary *previous=self.snapshot;BOOL changedPage=![browseText(previous[@"page"]) isEqualToString:browseText(snapshot[@"page"])];
 BOOL changedSections=![browseArray(previous[@"sections"]) isEqual:browseArray(snapshot[@"sections"])];
 BOOL changedSidebar=![browseArray(previous[@"sidebar"]) isEqual:browseArray(snapshot[@"sidebar"])];
 self.snapshot=snapshot;self.revision=revision;[self loadViewIfNeeded];
 UIButtonConfiguration *header=self.headerButton.configuration;header.title=browseText(snapshot[@"section"]);self.headerButton.configuration=header;
 self.titleLabel.text=browseText(snapshot[@"title"]);self.statusLabel.text=browseText(snapshot[@"status"]);
 self.refreshButton.hidden=![self.statusLabel.text containsString:@"No se pudo"];
 self.accountButton.hidden=browseArray(snapshot[@"sidebar"]).count==0;
 BOOL linkPage=[browseText(snapshot[@"page"]) isEqualToString:@"LinkSettings"];
 self.legacyButton.hidden=linkPage;
 self.legacyButton.accessibilityLabel=@"Más opciones";
 self.searchButton.hidden=![snapshot[@"search_mode"] boolValue];
 UIButtonConfiguration *search=self.searchButton.configuration;search.title=browseText(snapshot[@"query"]).length?browseText(snapshot[@"query"]):@"Buscar canciones, artistas y álbumes";self.searchButton.configuration=search;
 NSDictionary *current=[snapshot[@"current"] isKindOfClass:NSDictionary.class]?snapshot[@"current"]:nil;
 // No permanent player on Inicio: only a compact route to the current song on other pages.
 self.playingButton.hidden=(!current||[browseText(snapshot[@"page"]) isEqualToString:@"Home"]);
 if(current){UIButtonConfiguration *cfg=self.playingButton.configuration;cfg.title=[NSString stringWithFormat:@"%@  ·  %@",browseText(current[@"title"]),browseText(current[@"artist"])];self.playingButton.configuration=cfg;}
 if(changedSidebar||!previous){
  for(UIView *child in [self.sidebar.arrangedSubviews copy]){[self.sidebar removeArrangedSubview:child];[child removeFromSuperview];}
  for(NSDictionary *category in browseArray(snapshot[@"sidebar"])){
   UIButton *btn=[self pill:browseText(category[@"title"]) icon:browseText(category[@"icon"]) action:@selector(categoryPressed:)];
   BOOL selected=[category[@"selected"] boolValue];UIButtonConfiguration *cfg=browsePillConfiguration(selected);
   cfg.title=browseText(category[@"title"]);cfg.image=[UIImage systemImageNamed:browseText(category[@"icon"])];cfg.imagePadding=12;
   cfg.cornerStyle=UIButtonConfigurationCornerStyleCapsule;cfg.baseForegroundColor=browseInk();cfg.titleAlignment=UIButtonConfigurationTitleAlignmentLeading;
   cfg.contentInsets=NSDirectionalEdgeInsetsMake(14,23,14,23);btn.configuration=cfg;
   btn.contentHorizontalAlignment=UIControlContentHorizontalAlignmentLeading;btn.tag=[category[@"action"] integerValue];[self.sidebar addArrangedSubview:btn];
  }
 }
 self.sidebar.hidden=self.sidebar.arrangedSubviews.count==0;
 if(changedPage||changedSections||!previous){
  CGPoint offset=self.collection.contentOffset;NSIndexPath *focus=self.lastFocus;
  [self.collection reloadData];[self.collection.collectionViewLayout invalidateLayout];
  if(changedPage){self.lastFocus=nil;[self.collection setContentOffset:CGPointZero animated:NO];}
  else{[self.collection layoutIfNeeded];CGFloat maxY=MAX(0,self.collection.contentSize.height-self.collection.bounds.size.height);[self.collection setContentOffset:CGPointMake(0,MIN(offset.y,maxY)) animated:NO];
   if(focus&&focus.section<[self sections].count&&focus.item<[browseArray([self sectionAt:focus.section][@"items"]) count])[self.collection selectItemAtIndexPath:focus animated:NO scrollPosition:UICollectionViewScrollPositionNone];}
 }
 [self.view setNeedsLayout];
 if(changedPage||!previous){[self setNeedsFocusUpdate];[self updateFocusIfNeeded];}
}
-(NSInteger)numberOfSectionsInCollectionView:(UICollectionView *)collection{return [self sections].count;}
-(NSInteger)collectionView:(UICollectionView *)collection numberOfItemsInSection:(NSInteger)section{return browseArray([self sectionAt:section][@"items"]).count;}
-(UICollectionViewCell *)collectionView:(UICollectionView *)collection cellForItemAtIndexPath:(NSIndexPath *)indexPath{
 DaikiBrowseCell *cell=[collection dequeueReusableCellWithReuseIdentifier:@"tile" forIndexPath:indexPath];
 NSDictionary *section=[self sectionAt:indexPath.section];NSArray *items=browseArray(section[@"items"]);
 if(indexPath.item<items.count)[cell fill:items[indexPath.item] mode:browseText(section[@"mode"])];
 return cell;
}
-(UICollectionReusableView *)collectionView:(UICollectionView *)collection viewForSupplementaryElementOfKind:(NSString *)kind atIndexPath:(NSIndexPath *)indexPath{
 DaikiBrowseHeading *view=[collection dequeueReusableSupplementaryViewOfKind:kind withReuseIdentifier:@"heading" forIndexPath:indexPath];
 view.titleText.text=browseText([self sectionAt:indexPath.section][@"title"]);return view;
}
-(NSIndexPath *)indexPathForPreferredFocusedViewInCollectionView:(UICollectionView *)collection{
 NSIndexPath *p=self.lastFocus;
 if(p&&p.section<[self sections].count&&p.item<[collection numberOfItemsInSection:p.section])return p;
 return nil;
}
-(void)collectionView:(UICollectionView *)collection didUpdateFocusInContext:(UICollectionViewFocusUpdateContext *)context withAnimationCoordinator:(UIFocusAnimationCoordinator *)coordinator{
 if(context.nextFocusedIndexPath)self.lastFocus=context.nextFocusedIndexPath;
}
-(void)collectionView:(UICollectionView *)collection didSelectItemAtIndexPath:(NSIndexPath *)indexPath{
 NSArray *items=browseArray([self sectionAt:indexPath.section][@"items"]);if(indexPath.item<items.count)browseSend(self.revision,[items[indexPath.item][@"action"] integerValue]);
}
-(void)collectionView:(UICollectionView *)collection willDisplayCell:(UICollectionViewCell *)cell forItemAtIndexPath:(NSIndexPath *)indexPath{
 id action=self.snapshot[@"more"];
 if([action isKindOfClass:NSNumber.class]&&self.requestedMore!=self.revision&&indexPath.section+1==[self sections].count){
    NSInteger count=[collection numberOfItemsInSection:indexPath.section];if(indexPath.item+5>=count){self.requestedMore=self.revision;browseSend(self.revision,[action integerValue]);}
 }
}
-(void)pressesBegan:(NSSet<UIPress *> *)presses withEvent:(UIPressesEvent *)event{
 for(UIPress *p in presses)if(p.type==UIPressTypeMenu){[self menuPressed];return;}
 [super pressesBegan:presses withEvent:event];
}
@end
static DaikiBrowseController *daikiBrowseController;
static UIViewController *daikiBrowseHost(void){
 for(UIScene *s in UIApplication.sharedApplication.connectedScenes){
  if(![s isKindOfClass:UIWindowScene.class]||s.activationState!=UISceneActivationStateForegroundActive)continue;
  for(UIWindow *w in ((UIWindowScene*)s).windows)if(w.isKeyWindow&&w.rootViewController)return w.rootViewController;
 }
 return nil;
}
void daiki_browse_sync(const char *payload,uint64_t revision){
 NSString *copy=payload?[NSString stringWithUTF8String:payload]:nil;if(!copy.length)return;
 NSData *data=[copy dataUsingEncoding:NSUTF8StringEncoding];
 id decoded=[NSJSONSerialization JSONObjectWithData:data options:0 error:nil];if(![decoded isKindOfClass:NSDictionary.class])return;
 dispatch_block_t apply=^{
  UIViewController *host=daikiBrowseHost();if(!host||!host.view.window)return;
  if(daikiBrowseController.parentViewController!=host){
   [daikiBrowseController willMoveToParentViewController:nil];[daikiBrowseController.view removeFromSuperview];[daikiBrowseController removeFromParentViewController];
   daikiBrowseController=[DaikiBrowseController new];[host addChildViewController:daikiBrowseController];[daikiBrowseController applySnapshot:decoded revision:revision];
   daikiBrowseController.view.frame=host.view.bounds;daikiBrowseController.view.autoresizingMask=UIViewAutoresizingFlexibleWidth|UIViewAutoresizingFlexibleHeight;
   [host.view addSubview:daikiBrowseController.view];[daikiBrowseController didMoveToParentViewController:host];
  } else [daikiBrowseController applySnapshot:decoded revision:revision];
  BOOL wasHidden=daikiBrowseController.view.hidden;
  daikiBrowseController.view.hidden=NO;daikiBrowseController.view.userInteractionEnabled=YES;
  [host.view bringSubviewToFront:daikiBrowseController.view];atomic_store(&daikiBrowseVisible,1);
  if(wasHidden||daikiBrowseController.revision==1){[host setNeedsFocusUpdate];[host updateFocusIfNeeded];}
 };
 if(NSThread.isMainThread)apply();else dispatch_async(dispatch_get_main_queue(),apply);
}
void daiki_browse_hide(void){
 atomic_store(&daikiBrowseVisible,0);
 dispatch_block_t hide=^{if(daikiBrowseController){daikiBrowseController.view.hidden=YES;daikiBrowseController.view.userInteractionEnabled=NO;}};
 if(NSThread.isMainThread)hide();else dispatch_async(dispatch_get_main_queue(),hide);
}
