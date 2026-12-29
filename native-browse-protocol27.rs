//! Native display actions are not replayed across a data revision.
pub(crate) fn accepted_index(current:u64, event:u64, index:i32, count:usize)->Option<usize>{
    (current == event && index >= 0 && (index as usize) < count).then_some(index as usize)
}
#[cfg(test)] mod tests{
    use super::*;
    #[test] fn accepted_only_for_current_snapshot(){
        assert_eq!(accepted_index(14,14,2,3),Some(2));
        assert_eq!(accepted_index(14,13,2,3),None);
        assert_eq!(accepted_index(14,15,2,3),None);
        assert_eq!(accepted_index(14,14,-1,3),None);
        assert_eq!(accepted_index(14,14,3,3),None);
    }
}
